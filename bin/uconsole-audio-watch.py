import collections, datetime, json, logging.handlers, os, pathlib, re, subprocess, time

P = pathlib.Path
pcm = P('/proc/asound/uConsole/pcm0p/sub0')
debug = P('/sys/kernel/debug')
def read(p):
    try: return P(p).read_text().strip()
    except OSError as e: return str(e)

def selected(data, pattern):
    return [s.strip() for s in data.splitlines() if re.search(pattern,s,re.I)][-20:] or ['unavailable']

def command(*args):
    try: return subprocess.run(args, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired): return ''

class Meter:
    def __init__(self):
        self.base = None
        self.bad = 0
        self.last = 0
    def sample(self,t,key,x,rate):
        if not key or not self.base or self.base[1]!=key or x<self.last_x or t-self.last>1.2:
            self.base = (t,key,x) if key else None
            self.bad = 0
        self.last,self.last_x = t,x
        if not self.base or t-self.base[0]<1: return None
        hz = (x-self.base[2])/(t-self.base[0])
        self.base = t,key,x
        self.bad = self.bad+1 if abs(hz/rate-1)>.1 else 0
        return round(hz)

def main():
    os.umask(0o077)
    folder=P.home()/'.local/state/uconsole-audio'
    folder.mkdir(parents=True,exist_ok=True)
    log=logging.getLogger('audio')
    log.setLevel(logging.INFO)
    log.addHandler(logging.handlers.RotatingFileHandler(folder/'events.jsonl',maxBytes=2097152,backupCount=4))
    boot=read('/proc/sys/kernel/random/boot_id')
    def save(**data):
        log.info(json.dumps(dict(boot=boot,at=datetime.datetime.now().astimezone().isoformat(),**data)))
    ring=collections.deque(maxlen=70)
    meter=Meter()
    previous=None
    offset=None
    until=0
    first=True
    resets=collections.deque(maxlen=6)
    previous_state=None
    episode=False
    stable=0
    last_health=-100
    params=""
    rate=48000
    dma=selected(read(debug/'dmaengine/summary'),'audio_out:tx')[0].split()[0]
    def details():
        kernel=command('journalctl','-k','-b','--no-pager','-n','300','-o','short-monotonic')
        save(kernel=selected(kernel,'PM: suspend (entry|exit)|rp1.audio|audio_out|'+re.escape(dma)),
             clocks=selected(read(debug/'clk/clk_summary'),'audio_out|pll_audio'),
             dma=selected(read(debug/'dmaengine/summary'),'audio_out'),
             irq=selected(read('/proc/interrupts'),'dw_axi_dmac_platform'))
    # Follow only audio DMA errors. No polling subprocess per sample.
    stream=subprocess.Popen(['journalctl','-k','-b','-n','0','-f','-o','cat','-g',dma+'.*IRQ with no descriptors'],stdout=subprocess.PIPE)
    os.set_blocking(stream.stdout.fileno(),False)
    top=None
    while True:
        now=time.monotonic()
        bt=time.clock_gettime(time.CLOCK_BOOTTIME)
        reasons=[]
        if offset is None: reasons.append('start')
        elif bt-now-offset>.5:
            reasons.append('resume')
            meter=Meter()
            first=True
            resets.clear()
            previous=None
            until=0
            episode=False
            previous_state=None
            stable=0
        offset=bt-now
        status=read(pcm/'status')
        fields=dict(re.findall(r'^(\w+)\s*:\s*(\S+)',status,re.M))
        state=fields.get('state',status.splitlines()[0][:100] if status else 'missing')
        running=state=='RUNNING'
        key=(fields.get('owner_pid'),fields.get('trigger_time')) if running else None
        if running and key!=previous:
            params=read(pcm/'hw_params')
            match=re.search(r'rate: (\d+)',params)
            rate=int(match[1]) if match else 48000
            resets.append(now)
            if first:
                reasons.append('first playback')
                first=False
            if not episode and len(resets)==6 and now-resets[0]<10:
                reasons.append('repeated starts')
                episode=True
        if resets and now-resets[-1]>10:
            episode=False
            resets.clear()
        if key!=previous: stable=0
        previous=key
        hz=meter.sample(now,key if 'hw_ptr' in fields else None,int(fields.get('hw_ptr',0)),rate if running else 48000)
        row=dict(t=round(now,3),bt=round(bt,3),pcm=fields or state,hz=hz)
        if running: row['params']=params
        if running and (hz is not None or until>now):
            row['interrupts']=selected(read('/proc/interrupts'),'dw_axi_dmac_platform')
        ring.append(row)
        if meter.bad==3 and hz is not None:
            reasons.append('2x' if 1.8<=hz/rate<=2.2 else 'abnormal rate')
        if state=='XRUN' and previous_state!='XRUN': reasons.append('XRUN')
        if previous_state!=state and previous_state is not None and state in ('closed','RUNNING'):
            save(transition=[previous_state,state])
        previous_state=state
        if hz is not None:
            stable=stable+1 if abs(hz/rate-1)<.05 else 0
            if stable==4 and (episode or now-last_health>60):
                save(event=['stable playback'],sample=row)
                last_health=now
                episode=False
                resets.clear()
        if stream.stdout.read(): reasons.append('DMA IRQ')
        if stream.poll() is not None:
            raise RuntimeError('journalctl stopped')
        if top and top.poll() is not None:
            save(pipewire=selected(top.stdout.read(),'platform-uconsole-sound'))
            top=None
        if reasons and ('resume' in reasons or 'first playback' in reasons or not until):
            save(event=reasons,before=[s for s in ring if now-s['t']<=30])
            details()
            if not top:
                top=subprocess.Popen(['timeout','5','pw-top','-b','-n','3'],stdout=subprocess.PIPE,text=True)
            until=now+30
        elif reasons and now<until: save(event=reasons)
        if until:
            save(sample=row)
            if now>=until:
                details()
                save(event=['end'],bad_windows=meter.bad)
                until=0
        time.sleep(.5 if running or state=='XRUN' else 2)

if __name__=='__main__': main()
