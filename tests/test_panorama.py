#!/usr/bin/env python3
"""Run with python3 tests/test_panorama.py; isolated temporary state, no desktop changes."""
import copy
import contextlib
import fcntl
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import physical_panorama as panorama
from PIL import Image
from physical_panorama import parse_kscreen,physical_layout,framing,source_box

def kscreen(name,width,height,x,y,scale,rotation,mm,priority,enabled=True):
    return dict(name=name,enabled=enabled,connected=True,currentModeId='1',rotation=rotation,scale=scale,priority=priority,
                pos=dict(x=x,y=y),sizeMM=dict(width=mm[0],height=mm[1]),
                modes=[dict(id='0',size=dict(width=640,height=480),refreshRate=60.0),
                       dict(id='1',size=dict(width=width,height=height),refreshRate=119.88)])
def outputs_at(left_y=230,right_y=480,rotation=1,internal=True):
    return parse_kscreen(dict(outputs=[
        kscreen('DP-1',3840,2160,1920,0,1.5,rotation,(600,340),1),
        kscreen('HDMI-A-1',1920,1080,0,left_y,1.0,rotation,(540,310),2),
        kscreen('eDP-1',1920,1200,4480,right_y,1.25,rotation,(300,190),3,enabled=internal)]))

outputs=outputs_at()
layout=physical_layout(outputs,{})
assert layout['canvas_logical']==[6016,1440]
assert layout['canvas_mm']==[1440,340]
byname={o['name']:o for o in outputs}
left,center,right=(byname[x] for x in ('HDMI-A-1','DP-1','eDP-1'))
assert left['physical_position'][0]+left['mm'][0]==center['physical_position'][0]
assert center['physical_position'][0]+center['mm'][0]==right['physical_position'][0]
assert abs(right['physical_position'][1]+right['mm'][1]-center['physical_position'][1]-center['mm'][1])<1e-9
aligned_top=physical_layout(outputs_at(right_y=0), {})
top_byname={o['name']:o for o in aligned_top['outputs']}
assert top_byname['eDP-1']['physical_position'][1]==top_byname['DP-1']['physical_position'][1]
frame=framing(dict(width=14400,height=3400),layout,{})
assert frame['valid'] and frame['density']==10
for a,b in ((left,center),(center,right)):
 assert source_box(a,frame)[2]==source_box(b,frame)[0]
 # A shared physical seam point maps to exactly the same source Y on either output.
 y=max(a['physical_position'][1],b['physical_position'][1])+10
 ay=source_box(a,frame)[1]+(y-a['physical_position'][1])*frame['density']
 by=source_box(b,frame)[1]+(y-b['physical_position'][1])*frame['density']
 assert abs(ay-by)<1e-9
assert not framing(dict(width=1920,height=1080),layout,{})['valid']
assert not framing(dict(width=9000,height=9000),layout,{})['valid']
rotated=outputs_at(rotation=2)
rotated_left=next(o for o in rotated if o['name']=='HDMI-A-1')
assert rotated_left['pixels']==[1080,1920] and rotated_left['mm']==[310,540]
stacked=outputs_at()
for index,o in enumerate(stacked):o['position']=[-100,index*1500-400]
changed=physical_layout(stacked,{})
assert changed['canvas_mm']!=layout['canvas_mm']
assert all(min(o['physical_position'])>=0 for o in changed['outputs'])
assert len(outputs_at(internal=False))==2
missing=outputs_at();missing[0]['mm']=[0,0]
assert physical_layout(missing,{})['outputs'][0]['size_fallback']
calibrated=physical_layout(outputs_at(),{'monitors':{'HDMI-A-1':{'offset_mm':[0,5]}}})
calibrated_left=next(o for o in calibrated['outputs'] if o['name']=='HDMI-A-1')
assert abs(calibrated_left['physical_position'][1]-left['physical_position'][1]-5)<1e-9
edid=bytearray(128);edid[:8]=bytes.fromhex('00ffffffffffff00')
block=bytearray(18);block[0]=1;block[2]=1920&255;block[4]=(1920>>8)<<4;block[5]=1080&255;block[7]=(1080>>8)<<4
block[12]=543&255;block[13]=302&255;block[14]=((543>>8)<<4)|(302>>8)
edid[54:72]=block;edid[-1]=(-sum(edid[:-1]))%256
assert panorama.edid_size(edid,[1920,1080])==[543,302]
assert panorama.edid_size(edid,[1280,720])==[543,302]
assert panorama.edid_size(bytes(128),[1920,1080]) is None
corrupt=bytearray(edid);corrupt[20]^=1
assert panorama.edid_size(corrupt,[1920,1080]) is None
with tempfile.TemporaryDirectory() as directory:
 connector=Path(directory)/'card1-HDMI-A-1';connector.mkdir();(connector/'edid').write_bytes(edid)
 refined=panorama.refine_sizes(outputs_at(),Path(directory))
 assert next(o for o in refined if o['name']=='HDMI-A-1')['mm']==[543,302]
 refined=panorama.refine_sizes(outputs_at(rotation=2),Path(directory))
 assert next(o for o in refined if o['name']=='HDMI-A-1')['mm']==[302,543]
physical_settings={'monitors':{'DP-1':{'position_mm':[0,0]},'HDMI-A-1':{'position_mm':[-560,30]},'eDP-1':{'position_mm':[625,150]}}}
measured=physical_layout(outputs_at(),physical_settings)
assert measured['canvas_mm']==[1485,340]
virtual_moved=outputs_at(left_y=500,right_y=100)
remeasured=physical_layout(virtual_moved,physical_settings)
assert [o['physical_position'] for o in measured['outputs']]==[o['physical_position'] for o in remeasured['outputs']]
byname={o['name']:o for o in measured['outputs']}
assert byname['DP-1']['physical_position'][0]-byname['HDMI-A-1']['physical_position'][0]-byname['HDMI-A-1']['mm'][0]==20
assert byname['eDP-1']['physical_position'][0]-byname['DP-1']['physical_position'][0]-byname['DP-1']['mm'][0]==25
with tempfile.TemporaryDirectory() as temporary:
 root=Path(temporary)
 panorama.STATE=root/'state';panorama.STATE.mkdir()
 panorama.CONFIG_HOME=root/'xdg-config'
 panorama.UNITS=root/'units'
 panorama.LOGIN=root/'login'
 original_lockscreen=panorama.plasma_lockscreen
 original_lockscreen_restore=panorama.plasma_lockscreen_restore
 panorama.plasma_lockscreen=lambda:None
 panorama.plasma_lockscreen_restore=lambda:None
 wallpaper_calls=[]
 def record_wallpapers(wanted):
  wallpaper_calls.append(wanted)
  return dict(changed=True,previous={'0,0':{'plugin':'org.kde.image','image':'file:///original.jpg'}},missing=[])
 original_wallpapers=panorama.plasma_wallpapers
 panorama.plasma_wallpapers=record_wallpapers
 small_layout=dict(canvas_mm=[100,50],outputs=[dict(name='test',position=[0,0],pixels=[100,50],mm=[100,50],physical_position=[0,0])])
 for mode,color in [('RGB',(20,40,60)),('L',80)]:
  source=root/(mode+'.png');Image.new(mode,(200,100),color).save(source)
  row=dict(id=mode,file=source.name,path=str(source),width=200,height=100)
  destination=root/('render-'+mode)
  panorama.render(row,small_layout,{},destination)
  with Image.open(destination/'test.jpg') as result:
   assert result.size==(100,50) and result.mode=='RGB'
   assert max(abs(a-b) for a,b in zip(result.getpixel((50,25)),color if mode=='RGB' else (80,80,80)))<=2
 original_render=panorama.render
 panorama.prepare([row],small_layout,{})
 cached=panorama.generation_path(row,small_layout,{})
 assert panorama.ready(cached,small_layout)
 def no_render(*args): raise AssertionError('Prepared panorama was decoded again')
 panorama.render=no_render
 panorama.prepare([row],small_layout,{})
 changed_layout=copy.deepcopy(small_layout)
 changed_layout['outputs'][0]['pixels']=[200,100]
 assert panorama.generation_path(row,changed_layout,{})!=cached
 assert not panorama.ready(panorama.generation_path(row,changed_layout,{}),changed_layout)
 assert panorama.generation_path(dict(row,width=400,focus=[0.2,0.5]),small_layout,{})!=panorama.generation_path(dict(row,width=400),small_layout,{})
 assert panorama.generation_path(dict(row,source='1:2'),small_layout,{})!=panorama.generation_path(dict(row,source='1:3'),small_layout,{})
 (cached/'geometry.json').unlink()
 assert not panorama.ready(cached,small_layout)
 panorama.render=original_render
 # Folder mode: subfolders become groups, unreadable files are skipped.
 folder=root/'folder';(folder/'space').mkdir(parents=True)
 Image.new('RGB',(300,100)).save(folder/'wide.jpg');Image.new('RGB',(600,200)).save(folder/'space'/'nebula.png')
 (folder/'broken.jpg').write_text('not an image');(folder/'notes.txt').write_text('ignored')
 scanned={r['id']:r for r in panorama.catalog({'images':str(folder)})}
 assert set(scanned)=={'wide','space/nebula'}
 assert scanned['wide']['group']=='default' and scanned['space/nebula']['group']=='space'
 assert scanned['space/nebula']['width']==600 and Path(scanned['space/nebula']['path']).is_file()
 try: panorama.catalog({'images':str(root/'missing')});raise AssertionError('missing folder accepted')
 except ValueError: pass
 dirs=root/'user-dirs.dirs';dirs.write_text('XDG_PICTURES_DIR="$HOME/Bilder"\n')
 saved_home=panorama.CONFIG_HOME;panorama.CONFIG_HOME=root
 assert panorama.pictures()==Path.home()/'Bilder'
 panorama.CONFIG_HOME=saved_home
 # Manifest mode keeps curated metadata (groups, focus, per-image limits).
 panorama.CONFIG=root/'settings.json';panorama.CONFIG.write_text(json.dumps({'group':'abstract','images':str(root)}))
 rows=[dict(id='current',title='Current',file='RGB.png',width=200,height=100,group='additional'),
       dict(id='other1',title='Other 1',file='L.png',width=200,height=100,group='abstract'),
       dict(id='other2',title='Other 2',file='RGB.png',width=200,height=100,group='abstract')]
 (root/'manifest.json').write_text(json.dumps(rows))
 rows=panorama.catalog({'images':str(root)})
 (panorama.STATE/'state.json').write_text(json.dumps(dict(panorama='current')))
 panorama.geometry=lambda settings:small_layout
 original_apply=panorama.apply
 events=[]
 barrier=None
 def traced_render(row,layout,settings,destination):
  events.append(('render',row['id'],threading.current_thread().name))
  if barrier is not None: barrier.wait(timeout=5)
  return original_render(row,layout,settings,destination)
 def traced_apply(layout,generation):
  events.append(('apply',json.loads((generation/'geometry.json').read_text())['panorama']))
  return original_apply(layout,generation)
 panorama.render=traced_render;panorama.apply=traced_apply
 saved_argv=sys.argv
 sys.argv=['panorama','reload'];panorama.main()
 assert [e[:2] for e in events]==[('render','current'),('apply','current'),('render','other1'),('render','other2')]
 assert json.loads((panorama.STATE/'state.json').read_text())['panorama']=='current'
 for other in rows[1:]:
  shutil.rmtree(panorama.generation_path(other,small_layout,{}))
 events.clear();barrier=threading.Barrier(2)
 sys.argv=['panorama','reload','--fast'];panorama.main()
 assert events[0]==('apply','current')
 assert {e[1] for e in events[1:]}=={'other1','other2'}
 assert len({e[2] for e in events[1:]})==2
 barrier=None;events.clear()
 # fit follows a stepwise hotplug until the layout is stable and never prepares other images.
 sequence=iter([small_layout,changed_layout,changed_layout,changed_layout])
 panorama.geometry=lambda settings:next(sequence)
 saved_sleep=panorama.time.sleep;panorama.time.sleep=lambda seconds:None
 sys.argv=['panorama','fit'];panorama.main()
 panorama.time.sleep=saved_sleep;panorama.geometry=lambda settings:small_layout
 assert [e[:2] for e in events]==[('apply','current'),('render','current'),('apply','current')]
 assert json.loads((panorama.STATE/'state.json').read_text())['layout']==changed_layout
 events.clear()
 def apply_after_plasma_catches_up(layout,generation):
  if not events:
   events.append(('desktop pending',))
   raise panorama.PlasmaLayoutChanged('Plasma has no desktop at 0,0')
  return traced_apply(layout,generation)
 panorama.apply=apply_after_plasma_catches_up
 panorama.geometry=lambda settings:changed_layout
 panorama.time.sleep=lambda seconds:None
 panorama.main()
 assert [event[0] for event in events]==['desktop pending','apply']
 panorama.apply=traced_apply
 panorama.time.sleep=saved_sleep
 # fit crops the shown image even to a layout it is unsuitable for, instead of swapping it.
 original_framing=panorama.framing
 panorama.framing=lambda row,layout,settings:dict(original_framing(row,layout,settings),valid=row['id']!='current')
 panorama.time.sleep=lambda seconds:None
 panorama.geometry=lambda settings:small_layout
 sys.argv=['panorama','fit'];panorama.main()
 assert json.loads((panorama.STATE/'state.json').read_text())['panorama']=='current'
 panorama.framing=original_framing;panorama.time.sleep=saved_sleep
 # Other layouts' caches survive until unused for keep_days; incomplete ones go immediately.
 generations=panorama.STATE/'generations'
 for name in ('recent-layout','stale-layout'):
  (generations/name).mkdir();(generations/name/'geometry.json').write_text(json.dumps(dict(layout=dict(outputs=[]))))
 os.utime(generations/'stale-layout',(0,0));(generations/'partial.tmp').mkdir()
 panorama.prune(rows,small_layout,{})
 assert (generations/'recent-layout').exists() and not (generations/'stale-layout').exists() and not (generations/'partial.tmp').exists()
 assert panorama.ready(panorama.generation_path(rows[1],small_layout,{}),small_layout)
 assert (panorama.STATE/'current').resolve().exists()
 events.clear()
 original_run=panorama.subprocess.run
 panorama.subprocess.run=lambda command,**kwargs:events.append(('systemctl',command[2:]))
 sys.argv=['panorama','static'];panorama.main()
 units=panorama.units()
 assert all((panorama.UNITS/name).read_text()==body for name,body in units.items())
 assert sys.executable in units['physical-panorama.service'] and 'PathChanged=%E/kwinoutputconfig.json' in units['physical-panorama-layout.path']
 assert '.py" fit\n' in units['physical-panorama-reload.service']
 assert events[0]==('systemctl',['daemon-reload'])
 assert ('systemctl',['disable','--now','physical-panorama.timer','physical-panorama-layout.path']) in events
 assert ('apply','current') in events
 assert events[-2:]==[('systemctl',['enable','physical-panorama-reload.service']),('systemctl',['enable','--now','physical-panorama-layout.path'])]
 events.clear();sys.argv=['panorama','slideshow'];panorama.main()
 # Units are unchanged, so no daemon-reload.
 assert events==[('systemctl',['enable','physical-panorama-reload.service']),('systemctl',['enable','--now','physical-panorama.timer','physical-panorama-layout.path'])]
 events.clear()
 sys.argv=['panorama','restore'];panorama.main()
 assert wallpaper_calls[-1]=={'0,0':{'plugin':'org.kde.image','image':'file:///original.jpg'}}
 # Applet operations use isolated files and systemctl replies, never the live session.
 running=[False]
 def systemctl_reply(command,**kwargs):
  events.append(('systemctl',command[2:]))
  return panorama.subprocess.CompletedProcess(command,0 if command[2]!='is-active' or running[0] else 3)
 panorama.subprocess.run=systemctl_reply
 def call(*arguments):
  sys.argv=['panorama',*arguments]
  with contextlib.redirect_stdout(io.StringIO()) as captured: panorama.main()
  return captured.getvalue()
 with (panorama.STATE/'lock').open('w') as held:
  fcntl.flock(held,fcntl.LOCK_EX)
  status=json.loads(call('status','--json'))
 assert not status['active'] and not status['slideshow'] and status['interval']==15
 assert status['group']=='abstract' and status['eligible']==2
 assert {group['id']:group['count'] for group in status['groups']}=={'all':3,'abstract':2,'additional':1}
 settings=json.loads(panorama.CONFIG.read_text());settings['custom']={'preserve':True}
 panorama.CONFIG.write_text(json.dumps(settings))
 before=panorama.CONFIG.read_text()
 for group in ('typo',''):
  try: call('configure','--group',group);raise AssertionError('unknown group accepted')
  except ValueError: pass
  assert panorama.CONFIG.read_text()==before
 call('configure','--group','all','--interval','30')
 assert json.loads(panorama.CONFIG.read_text())['custom']=={'preserve':True}
 assert 'OnUnitActiveSec=30min' in (panorama.UNITS/'physical-panorama.timer').read_text()
 status=json.loads(call('status','--json'))
 assert status['active'] and status['login_screen'] is False
 # Desk view: every live screen has its physical rect and an existing crop of the shown generation.
 assert status['screens'] and all(len(screen['rect'])==4 and Path(screen['image']).is_file() for screen in status['screens'])
 call('next','--id','other1');call('next','--id','other2')
 assert json.loads(call('status','--json'))['can_previous']
 call('previous')
 assert json.loads((panorama.STATE/'state.json').read_text())['panorama']=='other1'
 # Missing/deleted historical IDs are skipped; previous never re-appends the popped entry.
 state=json.loads((panorama.STATE/'state.json').read_text())
 state['history']=['current','deleted','other1'];(panorama.STATE/'state.json').write_text(json.dumps(state))
 call('previous')
 state=json.loads((panorama.STATE/'state.json').read_text())
 assert state['panorama']=='current' and state['history']==['current']
 assert not json.loads(call('status','--json'))['can_previous']
 try: call('previous');raise AssertionError('empty history accepted')
 except ValueError: pass
 shutil.rmtree(panorama.generation_path(rows[1],small_layout,{}))
 call('next','--id','other1')
 assert panorama.ready(panorama.generation_path(rows[1],small_layout,{}),small_layout)
 running[0]=True;events.clear()
 call('configure','--interval','60')
 assert ('systemctl',['restart','physical-panorama.timer']) in events
 assert 'OnActiveSec=60min' in (panorama.UNITS/'physical-panorama.timer').read_text()
 assert json.loads(call('status','--json'))['slideshow']
 events.clear();call('slideshow','--interval','5')
 assert ('systemctl',['restart','physical-panorama.timer']) in events
 assert 'OnUnitActiveSec=5min' in (panorama.UNITS/'physical-panorama.timer').read_text()
 events.clear();call('slideshow','--interval','5')
 assert ('systemctl',['restart','physical-panorama.timer']) not in events
 # A timer restart may fire from the service's old timestamp: the scheduled command must skip it.
 before=(panorama.STATE/'state.json').read_text()
 assert 'keeping the current panorama' in call('next','--scheduled')
 assert (panorama.STATE/'state.json').read_text()==before
 saved_time=panorama.time.time
 latest=max(json.loads(before)['updated'],panorama.CONFIG.stat().st_mtime)
 panorama.time.time=lambda:latest+5*60+1
 call('next','--scheduled')
 assert (panorama.STATE/'state.json').read_text()!=before
 panorama.time.time=saved_time
 for interval in ('0','1441','oops'):
  before=panorama.CONFIG.read_text()
  with contextlib.redirect_stderr(io.StringIO()):
   try: call('configure','--interval',interval);raise AssertionError('invalid interval accepted')
   except SystemExit as error: assert error.code==2
  assert panorama.CONFIG.read_text()==before
 # Calibration saves detected connectors only and re-fits the current panorama even if it stops fitting.
 panorama.live_outputs=outputs_at
 settings=json.loads(panorama.CONFIG.read_text())
 settings['monitors']={'disconnected':{'size_mm':[20,30]},'DP-1':{'offset_mm':[20,10]}}
 panorama.CONFIG.write_text(json.dumps(settings))
 before=json.loads((panorama.STATE/'state.json').read_text())
 rects={'DP-1':[0,0,590,335],'HDMI-A-1':[630,40,550,310],'eDP-1':[-350,245,310,190]}
 call('calibrate','--monitors',json.dumps(rects))
 calibrated=json.loads((panorama.STATE/'state.json').read_text())
 assert calibrated['panorama']==before['panorama'] and calibrated['history']==before['history']
 assert calibrated['generation']!=before['generation'] and calibrated['layout']['canvas_mm']==[1530,435]
 assert next(o['physical_position'] for o in calibrated['layout']['outputs'] if o['name']=='DP-1')==[350,0]
 settings=json.loads(panorama.CONFIG.read_text())
 assert settings['monitors']['DP-1']=={'position_mm':[0,0],'size_mm':[590,335]}
 assert settings['monitors']['disconnected']=={'size_mm':[20,30]} and settings['custom']=={'preserve':True}
 before=panorama.CONFIG.read_text()
 for invalid in ({'DP-1':[0,0,1,1]},dict(rects,**{'DP-1':[0,0,0,1]}),dict(rects,**{'DP-1':[0,0,float('nan'),1]})):
  try: call('calibrate','--monitors',json.dumps(invalid));raise AssertionError('invalid calibration accepted')
  except ValueError: pass
 assert panorama.CONFIG.read_text()==before
 # A vanished desktop must leave the published crops and calibration in place.
 current=(panorama.STATE/'current').resolve()
 def missing_desktop(wanted): raise ValueError('Plasma has no desktop at 0,0')
 panorama.plasma_wallpapers=missing_desktop
 try: call('calibrate','--monitors',json.dumps(dict.fromkeys(rects)));raise AssertionError('missing desktop accepted')
 except ValueError: pass
 panorama.plasma_wallpapers=record_wallpapers
 assert panorama.CONFIG.read_text()==before and (panorama.STATE/'current').resolve()==current
 call('calibrate','--monitors',json.dumps(dict.fromkeys(rects)))
 assert json.loads(panorama.CONFIG.read_text())['monitors']=={'disconnected':{'size_mm':[20,30]}}
 assert json.loads((panorama.STATE/'state.json').read_text())['layout']['canvas_mm']==[1440,340]
 call('restore')
 panorama.CONFIG.write_text(json.dumps({'images':str(root/'missing')}))
 events.clear()
 call('calibrate','--monitors',json.dumps(rects))
 assert events==[] and 'DP-1' in json.loads(panorama.CONFIG.read_text())['monitors']
 panorama.subprocess.run=original_run;sys.argv=saved_argv
 panorama.plasma_wallpapers=original_wallpapers
 panorama.plasma_lockscreen=original_lockscreen
 panorama.plasma_lockscreen_restore=original_lockscreen_restore
print('PASS: native modes, fractional scale, offsets, unequal physical sizes, continuous seams, rotation, stacking, disabled outputs, EDID, calibration, suitability, folder/manifest catalogs, units, restore, stepwise hotplug, multi-layout cache')

# KDE Plasma backend: KScreen layout, units and wallpaper writes (plasmashell is mocked).
if shutil.which('node'):
    subprocess.run(['node', '-'], check=True, text=True, input='''
const assert = require('node:assert/strict');
const screens = [0, 1, 2].map(screen => ({
    screen, activity: screen === 2 ? '' : 'default', wallpaperPlugin: 'org.kde.image',
    readConfig: () => '', writeConfig(key, value) { this[key] = value; },
}));
const screenCount = screens.length;
const screenGeometry = screen => ({x: screen * 100, y: 0});
const desktopForScreen = screen => screens[screen];
const desktops = () => screens.filter(desktop => desktop.activity);
const print = text => assert.deepEqual(JSON.parse(text).missing, []);
''' + panorama.PLASMA_SCRIPT % json.dumps({
        f'{i * 100},0': dict(plugin='org.kde.image', image=f'crop-{i}') for i in range(3)
    }) + '''
assert.deepEqual(screens.map(desktop => desktop.Image), ['crop-0', 'crop-1', 'crop-2']);
''')

screens=dict(outputs=[kscreen('DP-1',3840,2160,1920,0,1.5,1,(597,336),1),kscreen('HDMI-A-1',1920,1080,0,0,1.0,2,(531,299),2),
                      kscreen('eDP-1',1920,1200,4480,480,1.25,1,(302,189),3),kscreen('DP-2',1920,1080,0,0,1,1,(1,1),4,enabled=False)])
plasma_outputs={o['name']:o for o in panorama.parse_kscreen(screens)}
assert sorted(plasma_outputs)==['DP-1','HDMI-A-1','eDP-1']
assert plasma_outputs['DP-1']['primary'] and plasma_outputs['DP-1']['logical']==[2560,1440] and plasma_outputs['DP-1']['mode']==[3840,2160,119880]
assert plasma_outputs['HDMI-A-1']['pixels']==[1080,1920] and plasma_outputs['HDMI-A-1']['mm']==[299,531] and plasma_outputs['HDMI-A-1']['transform']=='90'
assert plasma_outputs['HDMI-A-1']['mode'][:2]==[1920,1080]
try: panorama.parse_kscreen(dict(outputs=[kscreen('DP-1;x',1920,1080,0,0,1,1,(1,1),1)]));raise AssertionError('unsafe name accepted')
except ValueError: pass
try: panorama.parse_kscreen(dict(outputs=[]));raise AssertionError('empty layout accepted')
except ValueError: pass
plasma_units=panorama.units({'interval':30})
assert 'PathChanged=%E/kwinoutputconfig.json' in plasma_units['physical-panorama-layout.path']
assert 'After=plasma-plasmashell.service\n' in plasma_units['physical-panorama-reload.service']
assert 'WantedBy=graphical-session.target plasma-plasmashell.service\n' in plasma_units['physical-panorama-reload.service']
assert 'WantedBy=graphical-session.target' in plasma_units['physical-panorama.timer'] and 'OnActiveSec=30min' in plasma_units['physical-panorama.timer']
with tempfile.TemporaryDirectory() as directory:
    panorama.STATE=Path(directory)
    generation=panorama.STATE/'generations'/'g1';generation.mkdir(parents=True)
    plasma_layout=physical_layout(list(plasma_outputs.values()),{})
    calls=[]
    def fake(wanted,previous={'0,0':dict(plugin='org.kde.image',image='file:///old.jpg',fill=2)}):
        calls.append(wanted)
        return dict(changed=len(calls)==1,previous=previous,missing=[])
    panorama.plasma_wallpapers=fake
    panorama.DATA_HOME=Path(directory)/'data'
    lock_config={}
    def fake_run(command,**kwargs):
        if command[0]=='kwriteconfig6':
            if command[-1]=='--delete': lock_config.pop('plugin',None)
            else: lock_config['plugin']=command[-1]
        return panorama.subprocess.CompletedProcess(command,0)
    saved_run,saved_output=panorama.subprocess.run,panorama.subprocess.check_output
    panorama.subprocess.run=fake_run
    panorama.subprocess.check_output=lambda command,**kwargs:lock_config.get('plugin','')+'\n'
    assert original_apply(plasma_layout,generation)
    assert set(calls[0])=={'1920,0','0,0','4480,480'}
    assert calls[0]['4480,480']['image']==(generation.resolve()/'eDP-1.jpg').as_uri()
    assert (panorama.STATE/'current').resolve()==generation.resolve()
    assert json.loads((panorama.STATE/'backup-plasma.json').read_text())['0,0']['image']=='file:///old.jpg'
    # Unchanged generation and wallpapers: nothing to report, backup keeps the original wallpaper.
    assert not original_apply(plasma_layout,generation)
    package=panorama.DATA_HOME/'plasma/wallpapers'/panorama.LOCK_PLUGIN
    assert lock_config['plugin']==panorama.LOCK_PLUGIN and (package/'contents/ui/main.qml').is_file()
    assert json.loads((package/'metadata.json').read_text())['KPlugin']['Id']==panorama.LOCK_PLUGIN
    # Login screen: no sync until `login-screen` created the shared directory, then every apply copies the crops.
    assert '"file:///var/lib/physical-panorama/" + Screen.name' in panorama.LOGIN_QML
    panorama.LOGIN=Path(directory)/'login'
    (generation/'eDP-1.jpg').write_bytes(b'crop')
    original_apply(plasma_layout,generation)
    assert not panorama.LOGIN.exists()
    panorama.LOGIN.mkdir()
    original_apply(plasma_layout,generation)
    assert (panorama.LOGIN/'eDP-1.jpg').read_bytes()==b'crop' and not list(panorama.LOGIN.glob('*.tmp'))
    # The lock screen originally used Plasma's default; restore must delete the key, not write an empty plugin.
    assert json.loads((panorama.STATE/'backup-lockscreen.json').read_text())=={'plugin':''}
    panorama.plasma_lockscreen_restore()
    assert 'plugin' not in lock_config and not (panorama.STATE/'backup-lockscreen.json').exists()
    panorama.subprocess.run,panorama.subprocess.check_output=saved_run,saved_output
print('plasma backend ok')

