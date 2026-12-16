/* Keep nm-applet's existing menu/icon; expose live Wi-Fi details as its SNI title.
 * Waybar uses this title for the tray tooltip. Add Reset below Enable Wi-Fi.
 * Build: cc -Wall -Wextra -Werror -shared -fPIC -o wifi-tooltip.so wifi-tooltip.c -ldl
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { void **pdata; unsigned int len; } PtrArray;
static void (*real_title)(void *, const char *);
static void *indicator, *client;
static unsigned int timer;

static void reset_wifi(void *widget, void *data)
{
    (void)widget;
    (void)data;
    const char *(*home_dir)(void) = dlsym(RTLD_DEFAULT, "g_get_home_dir");
    int (*spawn)(const char *, char **, char **, int, void *, void *, int *, void **) =
        dlsym(RTLD_DEFAULT, "g_spawn_async");
    if (!home_dir || !spawn) return;
    char path[4096];
    int size = snprintf(path, sizeof path, "%s/.local/bin/uconsole-reiniciar-wifi", home_dir());
    if (size < 0 || (size_t)size >= sizeof path) return;
    char *argv[] = {path, NULL};
    spawn(NULL, argv, NULL, 0, NULL, NULL, NULL, NULL);
}

void gtk_menu_shell_append(void *menu, void *child)
{
    static void (*real_append)(void *, void *);
    if (!real_append) real_append = dlsym(RTLD_NEXT, "gtk_menu_shell_append");
    if (!real_append) return;
    real_append(menu, child);

    const char *(*get_label)(void *) = dlsym(RTLD_DEFAULT, "gtk_menu_item_get_label");
    const char *(*translate)(const char *, const char *) = dlsym(RTLD_DEFAULT, "g_dgettext");
    void *(*new_item)(const char *) = dlsym(RTLD_DEFAULT, "gtk_menu_item_new_with_label");
    void (*show)(void *) = dlsym(RTLD_DEFAULT, "gtk_widget_show");
    unsigned long (*connect_signal)(void *, const char *, void (*)(void *, void *),
                                    void *, void *, int) = dlsym(RTLD_DEFAULT, "g_signal_connect_data");
    if (!get_label || !new_item || !show || !connect_signal) return;
    const char *label = get_label(child);
    const char *wifi_label = translate ? translate(NULL, "Enable _Wi-Fi") : "Enable _Wi-Fi";
    if (!label || (strcmp(label, "Enable _Wi-Fi") && strcmp(label, wifi_label))) return;
    void *reset = new_item("Reset");
    connect_signal(reset, "activate", reset_wifi, NULL, NULL, 0);
    real_append(menu, reset);
    show(reset);
}

static int refresh(void *unused)
{
    (void)unused;
    void *(*client_new)(void *, void **) = dlsym(RTLD_DEFAULT, "nm_client_new");
    const PtrArray *(*devices)(void *) = dlsym(RTLD_DEFAULT, "nm_client_get_devices");
    int (*device_type)(void *) = dlsym(RTLD_DEFAULT, "nm_device_get_device_type");
    void *(*active_ap)(void *) = dlsym(RTLD_DEFAULT, "nm_device_wifi_get_active_access_point");
    unsigned char (*strength)(void *) = dlsym(RTLD_DEFAULT, "nm_access_point_get_strength");
    void *(*ssid)(void *) = dlsym(RTLD_DEFAULT, "nm_access_point_get_ssid");
    const void *(*bytes_data)(void *, size_t *) = dlsym(RTLD_DEFAULT, "g_bytes_get_data");
    char *(*ssid_utf8)(const void *, size_t) = dlsym(RTLD_DEFAULT, "nm_utils_ssid_to_utf8");
    void (*g_free)(void *) = dlsym(RTLD_DEFAULT, "g_free");
    if (!client_new || !devices || !device_type || !active_ap || !strength ||
        !ssid || !bytes_data || !ssid_utf8 || !g_free) return 1;
    if (!client) client = client_new(NULL, NULL);
    if (!client) return 1;
    const PtrArray *list = devices(client);
    if (!list) return 1;
    for (unsigned int i = 0; i < list->len; ++i) {
        void *dev = list->pdata[i];
        if (device_type(dev) != 2) continue; /* NM_DEVICE_TYPE_WIFI */
        void *ap = active_ap(dev);
        if (!ap) continue;
        void *bytes = ssid(ap);
        size_t len = 0;
        const void *data = bytes ? bytes_data(bytes, &len) : NULL;
        char *name = data ? ssid_utf8(data, len) : NULL;
        char text[1024];
        snprintf(text, sizeof text, "Wi-Fi: %s\nSeñal: %u%%", name ? name : "Red oculta", (unsigned int)strength(ap));
        real_title(indicator, text);
        g_free(name);
        return 1;
    }
    real_title(indicator, "Wi-Fi: sin conexión");
    return 1;
}

void app_indicator_set_title(void *item, const char *title)
{
    if (!real_title) real_title = dlsym(RTLD_NEXT, "app_indicator_set_title");
    if (!real_title) return;
    indicator = item;
    real_title(item, title);
    if (!timer) {
        unsigned int (*add_timer)(unsigned int, int (*)(void *), void *) =
            dlsym(RTLD_DEFAULT, "g_timeout_add_seconds");
        if (add_timer) timer = add_timer(5, refresh, NULL);
    }
}
