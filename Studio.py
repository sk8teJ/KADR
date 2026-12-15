import tkinter as tk, json,time,threading,subprocess,hashlib,random,sys,os,atexit
import copy
from tkinter import filedialog as fd,messagebox,simpledialog
from pathlib import Path
from PIL import Image,ImageTk,ImageOps,ImageDraw
from kadr_core import render_frame as core_frame, export_video as core_export, save_project, write_exposure_csv, normalize_shot, shift_action
from command_parser import parse_command, validate_proposal
from urllib.request import urlopen
D=Path(__file__).resolve().parent
W=D.parent/'work'
E=W/'engine'
os.chdir(D)
A=D/'assets'
A.mkdir(exist_ok=True)
URL='http://127.0.0.1:8188/'
def project_path(value):
    """Store local assets relative to the project folder when possible."""
    if not isinstance(value, str) or not value:
        return value
    try:
        path=Path(value)
        if path.is_absolute():
            return str(path.relative_to(D))
    except ValueError:
        pass
    return value
def portable_shots(values):
    result=copy.deepcopy(values)
    for s in result:
        for key in ('bg','actor'):
            if isinstance(s.get(key), str): s[key]=project_path(s[key])
            if isinstance(s.get(key), list): s[key]=[project_path(x) for x in s[key]]
        for track in s.get('tracks', []):
            if isinstance(track.get('image'), str): track['image']=project_path(track['image'])
            for row in track.get('exposure', []): row['image']=project_path(row.get('image'))
            for action in track.get('keyframes', []):
                for pose in action.get('poses', []):
                    if isinstance(pose, str):
                        action['poses'][action['poses'].index(pose)]=project_path(pose)
    return result
def api(endpoint,payload=None):
    return json.load(urlopen(URL+endpoint,json.dumps(payload).encode() if payload else None,timeout=10))
def ensure_engine():
    try:
        api('system_stats')
        return
    except OSError:pass
    status.set('Запуск ComfyUI на этом компьютере…')
    with open(W/'gpu.log','a',encoding='utf8') as log:
        proc=subprocess.Popen([W/'venv/Scripts/python.exe','main.py','--offline','--listen','127.0.0.1','--disable-auto-launch'],cwd=E,stdout=log,stderr=log,creationflags=0x08000000)
    atexit.register(proc.terminate)
    for _ in range(120):
        if proc.poll() is not None:break
        time.sleep(1)
        try:
            api('system_stats')
            return
        except OSError:pass
    raise Exception('Не удалось запустить ComfyUI. Журнал: '+str(W/'gpu.log'))
def execute(graph):
    ensure_engine()
    status.set('Локальный расчёт на GPU…')
    pid=api('prompt',{'prompt':graph})['prompt_id']
    for _ in range(600):
        time.sleep(1)
        h=api('history/'+pid).get(pid)
        if h:
            if '7' not in h['outputs']:raise Exception(str(h['status'])[-500:])
            return [E/'output'/im['subfolder']/im['filename'] for im in h['outputs']['7']['images']]
    raise TimeoutError('Проверь очередь ComfyUI')
def node(name,**args):return dict(class_type=name,inputs=args)
def between(first,last):
    files=[]
    for path in [first,last]:
        fn=hashlib.sha256(Path(path).read_bytes()).hexdigest()+'.png'
        with Image.open(path) as im:ImageOps.fit(im.convert('RGB'),(1024,576)).save(E/'input'/fn)
        files.append(fn)
    key=hashlib.sha256(('rife49x8'+''.join(files)).encode()).hexdigest()
    cache=A/(key+'.json')
    if cache.exists():return json.loads(cache.read_text())
    paths=execute({'1':node('LoadImage',image=files[0]),'2':node('LoadImage',image=files[1]),
        '3':node('ImageBatch',image1=['1',0],image2=['2',0]),
        '4':node('KadrRIFE',ckpt_name='rife49.pth',frames=['3',0],clear_cache_after_n_frames=4,multiplier=8,fast_mode=True,ensemble=False,scale_factor=1.0,dtype='float32',torch_compile=False,batch_size=1),
        '7':node('SaveImage',images=['4',0],filename_prefix='Between')})
    result=[]
    for i,p in enumerate(paths):
        dest=A/f'{key}_{i}.png'
        dest.write_bytes(p.read_bytes())
        result.append(str(dest))
    cache.write_text(json.dumps(result))
    return result
def generate(s):
    out=A/(hashlib.sha256(json.dumps([s['prompt'],s['seed'],'v1']).encode()).hexdigest()+'.png')
    if out.exists():return str(out)
    graph={'1':node('CheckpointLoaderSimple',ckpt_name='base.safetensors'),
    '2':node('EmptyLatentImage',width=768,height=432,batch_size=1),
    '3':node('CLIPTextEncode',clip=['1',1],text='anime background, cel shading, '+s['prompt']),
    '4':node('CLIPTextEncode',clip=['1',1],text='watermark, letters, blurry'),
    '5':node('KSampler',model=['1',0],positive=['3',0],negative=['4',0],latent_image=['2',0],seed=s['seed'],steps=20,cfg=7,sampler_name='euler',scheduler='normal',denoise=1),
    '6':node('VAEDecode',samples=['5',0],vae=['1',2]),'7':node('SaveImage',images=['6',0],filename_prefix='Studio')}
    out.write_bytes(execute(graph)[0].read_bytes())
    return str(out)
def shot(i):
    return dict(name=f'План {i:02}',seconds=4,zoom=8,rain=True,prompt='empty railway station at night, neon reflections, moonlit clouds',seed=42+i,bg='',actor='',line='')
def frame(s,f,w=960):
    t=f/(24*s['seconds'])
    h=w*9//16
    z=1+t*s['zoom']/100
    if s['bg']:
        bg=s['bg']
        if isinstance(bg,list):bg=bg[min(len(bg)-1,int(t*len(bg)))]
        with Image.open(bg) as src:im=ImageOps.fit(src.convert('RGB'),(w,h),bleed=(1-1/z)/2)
    else:
        im=Image.new('RGB',(w,h),'#192038')
        d=ImageDraw.Draw(im)
        r=random.Random(22)
        def rect(x,y,a,b,c):d.rectangle(tuple(int((v-ctr)*z*w/960+ctr*w/960) for v,ctr in zip((x,y,a,b),(480,270,480,270))),c)
        for y in range(540):rect(0,y,960,y+1,(25+y//4,30+y//10,64+y//8))
        x=int(w*(.68+.17*z))
        d.ellipse((x-w//22,h//5-w//22,x+w//22,h//5+w//22),'#ffe3bd')
        for layer in range(2):
            for x in range(0,960,60):
                y=r.randrange(165,360)+100*layer
                rect(x,y,x+60,540,['#323352','#14192d'][layer])
                for a in range(x+6,x+55,12):
                    for b in range(y+10,530,18):
                        if r.random()<.24:rect(a,b,a+5,b+7,r.choice(['#f8ae82','#677394']))
    if s['actor']:
        with Image.open(s['actor']) as src:
            p=src.convert('RGBA')
            p.thumbnail((w,h))
            im.paste(p,((w-p.width)//2,h-p.height),p)
    if s['rain']:
        d=ImageDraw.Draw(im,'RGBA')
        r=random.Random(7)
        for _ in range(230):
            y=(r.random()+f*.045)%1*h
            x=(r.random()-y/h*.12)%1*w
            d.line((x,y,x-w*.003,y+h*.04),(180,210,255,90))
    return im
def export(path,shots):
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','-','-c:v','libx264','-pix_fmt','yuv420p',path],stdin=subprocess.PIPE,creationflags=0x08000000)
    try:
        for s in shots:
            for f in range(24*s['seconds']):p.stdin.write(frame(s,f,1280).tobytes())
    finally:
        p.stdin.close()
        p.wait()
    if p.returncode:raise Exception('Ошибка FFmpeg')
    return path

# The editor and command-line jobs share the deterministic core. The legacy
# wrappers above remain for compatibility with existing imports.
frame = core_frame
export = core_export
if __name__=='__main__':
    root=tk.Tk()
    root.title('KADR   /   Монтажная   •   01')
    root.configure(bg='#13151d')
    root.option_add('*Font','{Segoe UI} 10')
    root.tk_setPalette(background='#191d28',foreground='#edf0ff',activeBackground='#394057',activeForeground='white',selectBackground='#544abd',selectForeground='white')
    file=D/'episode.json'
    shots=[normalize_shot(s) for s in (json.loads(file.read_text('utf8')) if file.exists() else [shot(1)])]
    idx=0
    playing=False
    busy=False
    fields={}
    def btn(box,label,fn):tk.Button(box,text=label,command=fn,relief='flat',bg='#30364b',padx=10,pady=5).pack(side='left',padx=3,pady=5)
    def save():
        s=shots[idx]
        try:
            values={k:v.get() for k,v in fields.items()}
            assert 1<=values['seconds']<=120 and 0<=values['zoom']<=80 and 0<=values['seed']<2**63
        except Exception:
            messagebox.showerror('Параметры','Длина 1–120 с, наезд 0–80 %, seed — целое положительное число')
            return False
        s.update(values)
        tmp=file.with_suffix('.tmp')
        save_project(tmp, portable_shots(shots))
        tmp.replace(file)
        write_exposure_csv(D/'exposure.csv', shots)
        refresh()
        return True
    def refresh():
        rail.delete(0,'end')
        for i,s in enumerate(shots):rail.insert('end',f"  {i+1:02}    {s['name']}    /    {s['seconds']} с")
        rail.selection_set(idx)
        rail.see(idx)
        bar.configure(to=shots[idx]['seconds']*24-1)
        if 'actions' in globals():
            actions.delete(0, 'end')
            for track in shots[idx].get('tracks', []):
                for action in track.get('keyframes', []):
                    actions.insert('end', f"{action.get('id','action')}  /  {action.get('start',0)}–{action.get('end',0)}  /  {track.get('id','track')}")
            draw_timeline()
        draw()
    def draw(*_):
        try:
            pic=ImageTk.PhotoImage(frame(shots[idx],bar.get(),768))
            screen.configure(image=pic)
            screen.pic=pic
        except Exception as e:status.set(str(e))
    def select(i):
        global idx,playing
        playing=False
        idx=i
        for k,v in fields.items():v.set(shots[i][k])
        bar.set(0)
        refresh()
    def jump(i):
        if save():select(i)
    def add():
        if save():
            shots.append(shot(len(shots)+1))
            select(len(shots)-1)
            save()
    def remove():
        if len(shots)>1 and messagebox.askyesno('Удалить','Убрать план из монтажа?'):
            shots.pop(idx)
            select(min(idx,len(shots)-1))
            save()
    def tick():
        global playing
        if playing:
            f=int((time.monotonic()-start)*24)
            if f>=shots[idx]['seconds']*24:
                if idx+1==len(shots):playing=False;bar.set(0);return
                select(idx+1)
                play()
                return
            bar.set(f)
            root.after(20,tick)
    def play():
        global playing,start
        if playing:playing=False;return
        if save():
            playing=True
            start=time.monotonic()-bar.get()/24
            tick()
    def attach(k):
        path=fd.askopenfilename(filetypes=[('Изображения','*.png *.jpg *.jpeg *.webp')])
        if path:
            data=Path(path).read_bytes()
            p=A/(hashlib.sha256(data).hexdigest()+Path(path).suffix)
            if not p.exists():p.write_bytes(data)
            shots[idx][k]=str(p)
            save()
    def job(fn,s=None):
        global busy
        if busy:return
        busy=True
        status.set('В работе…')
        def done(result,ok):
            global busy
            busy=False
            if ok and s is not None:s['bg']=result;save()
            status.set('Готово' if ok else str(result)[:95])
            if not ok:messagebox.showerror('Ошибка',str(result))
        def run():
            try:root.after(0,done,fn(),True)
            except Exception as e:root.after(0,done,str(e),False)
        threading.Thread(target=run,daemon=True).start()
    def render():
        if save():
            p=fd.asksaveasfilename(defaultextension='.mp4',filetypes=[('Видео','*.mp4')])
            if p:
                snapshot=[s.copy() for s in shots]
                job(lambda:export(p,snapshot))
    def gen():
        if save():
            s=shots[idx]
            data=s.copy()
            job(lambda:generate(data),s)
    def transition():
        if not save():return
        s=shots[idx]
        first=s['bg']
        if isinstance(first,list):first=first[0]
        if not first:return messagebox.showinfo('RIFE','Сначала выбери начальный рисунок кнопкой «Фон».')
        last=fd.askopenfilename(title='Конечный рисунок',filetypes=[('Изображения','*.png *.jpg *.jpeg *.webp')])
        if last:job(lambda:between(first,last),s)
    def selected_action():
        if 'actions' not in globals() or not actions.curselection():
            return None
        row = actions.get(actions.curselection()[0]).split('  /  ')[0]
        return row
    def shift_selected(offset):
        action_id = selected_action()
        if not action_id:
            status.set('Выбери действие в списке ключей')
            return
        try:
            shift_action(shots[idx], action_id, offset)
            save()
            status.set(f'Действие {action_id} сдвинуто на {offset:+d} кадров')
        except (KeyError, ValueError) as error:
            messagebox.showerror('Ключевое действие', str(error))
    def add_action():
        action_id = simpledialog.askstring('Новое действие', 'ID действия, например turn_head')
        if not action_id:
            return
        start = simpledialog.askinteger('Начало', 'Кадр начала', initialvalue=24, minvalue=0)
        end = simpledialog.askinteger('Конец', 'Кадр конца', initialvalue=40, minvalue=(start or 0) + 1)
        if start is None or end is None:
            return
        track = next((t for t in shots[idx].setdefault('tracks', []) if t.get('id') == 'motion'), None)
        if track is None:
            track = {'id': 'motion', 'kind': 'action', 'visible': True, 'keyframes': []}
            shots[idx]['tracks'].append(track)
        track['keyframes'].append({'id': action_id, 'start': start, 'end': end, 'poses': []})
        save()
        status.set(f'Добавлено действие {action_id}')
    def find_action(action_id):
        for track in shots[idx].get('tracks', []):
            for action in track.get('keyframes', []):
                if action.get('id') == action_id:
                    return action
        return None
    def edit_action():
        action_id=selected_action()
        action=find_action(action_id) if action_id else None
        if not action: return
        start=simpledialog.askinteger('Начало действия','Кадр начала',initialvalue=int(action.get('start',0)),minvalue=0)
        if start is None:return
        end=simpledialog.askinteger('Конец действия','Кадр конца',initialvalue=int(action.get('end',start+1)),minvalue=start+1)
        if end is None:return
        try:
            action['start'],action['end']=start,end
            save();status.set(f'Действие {action_id} обновлено')
        except Exception as error: messagebox.showerror('Ключевое действие',str(error))
    def relink_missing():
        missing=[]
        for s in shots:
            for key in ('bg','actor'):
                values=s.get(key,[]); values=values if isinstance(values,list) else [values]
                for value in values:
                    if value and not Path(value).exists():missing.append((s,key,value))
            for track in s.get('tracks',[]):
                for row in track.get('exposure',[]):
                    if row.get('image') and not Path(row['image']).exists():missing.append((s,track.get('id','track'),row['image']))
        if not missing:
            status.set('Нет отсутствующих файлов');return
        old=missing[0][2]
        path=fd.askopenfilename(title=f'Заменить отсутствующий файл: {Path(old).name}',filetypes=[('Изображения','*.png *.jpg *.jpeg *.webp')])
        if not path:return
        for s,key,value in missing:
            if value != old:continue
            if key in ('bg','actor'):
                s[key]=project_path(path)
            else:
                for track in s.get('tracks',[]):
                    for row in track.get('exposure',[]):
                        if row.get('image')==value:row['image']=project_path(path)
        save();status.set(f'Перепривязано: {Path(old).name}')
    pending_command=None
    def propose_command():
        global pending_command
        text=command_entry.get().strip()
        pending_command=parse_command(text)
        proposal.delete('1.0','end')
        proposal.insert('end',json.dumps(pending_command,ensure_ascii=False,indent=2))
        status.set('Предложение готово. Нажми «Применить» только после проверки.')
    def apply_command():
        global pending_command
        if not pending_command or pending_command.get('status')!='proposed':
            status.set('Нет подтверждённого предложения');return
        errors=validate_proposal(pending_command, int(shots[idx]['seconds']*24))
        if errors:
            status.set('Ошибка: '+'; '.join(errors));return
        for change in pending_command['changes']:
            if change.get('operation')=='shift':
                try: shift_action(shots[idx],change['id'],change['offset'])
                except (KeyError,ValueError) as error:
                    status.set(str(error));return
                continue
            track=next((t for t in shots[idx].setdefault('tracks',[]) if t.get('id')=='motion'),None)
            if track is None:
                track={'id':'motion','kind':'action','visible':True,'keyframes':[]};shots[idx]['tracks'].append(track)
            track['keyframes'].append({'id':change['id'],'start':change['start'],'end':change['end'],'poses':[],'degrees':change.get('degrees')})
        save();status.set('Команда применена');pending_command=None
    top=tk.Frame(root);top.pack(fill='x')
    tk.Label(top,text='  KADR    /    01    ',fg='#bcaaff',font=('Segoe UI',15,'bold')).pack(side='left')
    for l,fn in [('+ План',add),('Удалить',remove),('Фон',lambda:attach('bg')),('Персонаж PNG',lambda:attach('actor')),('Сохранить',save),('CSV кадров',lambda:(save(),messagebox.showinfo('CSV',str(D/'exposure.csv')))),('Экспорт MP4',render)]:btn(top,l,fn)
    side=tk.Frame(root);side.pack(side='right',fill='y',padx=12)
    rail=tk.Listbox(side,width=34,height=6,exportselection=False)
    rail.pack(fill='x')
    rail.bind('<Double-Button-1>',lambda e:jump(rail.nearest(e.y)))
    for k,l in [('name','Название'),('seconds','Длительность, с'),('zoom','Наезд, %'),('line','Реплика / заметка'),('prompt','Описание фона (EN)'),('seed','Seed')]:
        tk.Label(side,text=l,fg='#aab4cf').pack(anchor='w')
        fields[k]=(tk.IntVar if k in ('seconds','zoom','seed') else tk.StringVar)()
        tk.Entry(side,textvariable=fields[k],bg='#10131b',insertbackground='white').pack(fill='x',ipady=3)
    fields['rain']=tk.BooleanVar()
    tk.Checkbutton(side,text='Дождь',variable=fields['rain']).pack(anchor='w')
    row=tk.Frame(side);row.pack()
    btn(row,'Фон на GPU',gen)
    btn(row,'RIFE → кадр',transition)
    tk.Label(side,text='Ключевые действия',fg='#aab4cf').pack(anchor='w',pady=(12,0))
    actions=tk.Listbox(side,width=34,height=5,exportselection=False)
    actions.pack(fill='x')
    timeline=tk.Canvas(side,width=270,height=110,bg='#10131b',highlightthickness=0)
    timeline.pack(fill='x',pady=(4,0))
    def draw_timeline():
        if 'timeline' not in globals(): return
        timeline.delete('all')
        total=max(1,shots[idx].get('seconds',4)*24)
        timeline.create_text(4,4,anchor='nw',text=f'0     {total//2}     {total}',fill='#aab4cf')
        y=25
        colors=['#8b7bff','#4ecdc4','#ff9f68','#f06a9b']
        for ti,track in enumerate(shots[idx].get('tracks', [])):
            for action in track.get('keyframes', []):
                x1=4+260*int(action.get('start',0))/total
                x2=4+260*int(action.get('end',0))/total
                timeline.create_rectangle(x1,y,x2,max(y+14,y+1),fill=colors[ti%len(colors)],outline='')
                timeline.create_text(x1+2,y+2,anchor='nw',text=action.get('id','action')[:18],fill='white')
                y+=20
    action_row=tk.Frame(side);action_row.pack(fill='x')
    btn(action_row,'+ Действие',add_action)
    btn(action_row,'Изменить',edit_action)
    btn(action_row,'Перепривязать',relink_missing)
    tk.Label(side,text='Русская команда',fg='#aab4cf').pack(anchor='w',pady=(12,0))
    command_entry=tk.Entry(side,bg='#10131b',insertbackground='white')
    command_entry.pack(fill='x',ipady=3)
    command_entry.insert(0,'Поверни голову на 35 градусов с кадра 24 за 16 кадров')
    command_row=tk.Frame(side);command_row.pack(fill='x')
    btn(command_row,'Предложить',propose_command)
    btn(command_row,'Применить',apply_command)
    proposal=tk.Text(side,height=6,width=34,bg='#10131b',fg='#cbd3ee',insertbackground='white')
    proposal.pack(fill='x',pady=(2,0))
    btn(action_row,'← 8 кадров',lambda:shift_selected(-8))
    btn(action_row,'8 кадров →',lambda:shift_selected(8))
    screen=tk.Label(root);screen.pack(padx=10,pady=8,expand=True)
    bar=tk.Scale(root,orient='horizontal',command=draw,label='Кадр   /   24 fps',highlightthickness=0);bar.pack(fill='x')
    bottom=tk.Frame(root);bottom.pack(fill='x')
    btn(bottom,'▶  /  II',play)
    status=tk.StringVar(value='Двойной щелчок по плану для перехода   •   Локальный проект')
    tk.Label(bottom,textvariable=status).pack(side='left')
    select(0)
    root.protocol('WM_DELETE_WINDOW',lambda:root.destroy() if not busy and save() else status.set('Проверь параметры или дождись завершения'))
    if '--test' in sys.argv:root.after(400,root.destroy)
    root.mainloop()


