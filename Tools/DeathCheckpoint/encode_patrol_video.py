"""Encode external UE frames, with the recorded footstep bus when available."""
import bpy,json,sys,bisect
from pathlib import Path
folder=Path(sys.argv[sys.argv.index('--')+1]).resolve()
project=Path(__file__).resolve().parents[2]
assert not folder.is_relative_to(project),'Video must stay outside repository'
data=json.loads((folder/'recording.json').read_text())
assert data.get('passed') and data['frames']
frames=data['frames'];times=[f['seconds'] for f in frames]
if data.get('camera_mode')=='fixed':
    assert len({tuple(f['camera_position']) for f in frames})==1,'Fixed camera moved'
    assert len({tuple(f['camera_rotation']) for f in frames})==1,'Fixed camera rotated'
fps=30;count=round((times[-1]-times[0])*fps)+1
selected=[frames[max(0,bisect.bisect_right(times,times[0]+i/fps)-1)] for i in range(count)]
scene=bpy.context.scene;editor=scene.sequence_editor_create()
strip=editor.strips.new_image('UE gameplay',str(folder/'frames'/selected[0]['file']),channel=1,frame_start=1)
for frame in selected[1:]:strip.elements.append(frame['file'])
strip.frame_final_duration=count
size=bpy.data.images.load(str(folder/'frames'/selected[0]['file'])).size
scene.render.resolution_x=int(size[0])//2*2;scene.render.resolution_y=int(size[1])//2*2
scene.render.resolution_percentage=100
scene.render.fps=fps;scene.frame_start=1;scene.frame_end=count
scene.render.use_sequencer=True
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.sequencer_colorspace_settings.name='sRGB'

def caption(name,text,channel,start,end,position,font_size):
    if data.get('no_captions'):return
    title=editor.strips.new_effect(name,type='TEXT',channel=channel,frame_start=start,length=end-start)
    title.text=text;title.font_size=font_size;title.color=(1,1,1,1)
    title.location=position;title.alignment_x='CENTER'
    if hasattr(title,'use_shadow'):title.use_shadow=True
    if hasattr(title,'use_box'):
        title.use_box=True;title.box_color=(.015,.025,.03,.75);title.box_margin=.015
    return title

kitchen=data.get('kitchen_route',False)
is_player=data.get('camera_mode')=='player'
caption('Route',data.get('video_title') or ('FIRST-PERSON CHASE DEMO' if is_player else (('FIXED CAMERA' if data.get('camera_mode')=='fixed' else 'FOLLOW CAMERA') if data.get('demo') else ('KITCHEN > 1 > 2 > 3 > 4 > DESPAWN' if kitchen else 'PATROL  1 > 2 > 3 > 1'))),2,1,count+1,(.5,.94),24)
def stage(f):return f['phase'] if is_player else (f['target_index'],f.get('alive',True))
starts=[0]+[i for i in range(1,count) if stage(selected[i])!=stage(selected[i-1])]+[count]
for begin,end in zip(starts,starts[1:]):
    f=selected[begin]
    if is_player:
        text={'watch':'LIVING ROOM - WAITING FOR DETECTION','chased':'CHASE STARTED - TENSION AUDIO ON','escape':'ESCAPING WITH NORMAL MOVEMENT','hide':'IN COVER - WAITING FOR CHASE TO END','safe':'CHASE ENDED - TENSION FADES OUT','export':'CHASE ENDED'}.get(f['phase'],'')
    else:
        text='NEXT: '+str(f['target_index']+1)+'   |   1 SECOND STOP'
        if data.get('detour_guides') and f['target_index']==1:text='1 > 2  |  OUTSIDE THE SOFAS'
        if kitchen and f['target_index']==4:text='BACK IN KITCHEN  |  FINAL STOP'
        if not f.get('alive',True):text='ROUTE COMPLETE  |  ENEMY DESPAWNED'
    text=data.get('phase_captions',{}).get(f.get('phase'),text)
    caption('Target '+str(begin),text,3,begin+1,end+1,(.5,.06),18)
scene.render.image_settings.media_type='VIDEO'
scene.render.image_settings.file_format='FFMPEG'
scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264'
scene.render.ffmpeg.constant_rate_factor='HIGH';scene.render.ffmpeg.ffmpeg_preset='GOOD'
has_audio=bool(data.get('audio_file'))
if has_audio:
    editor.strips.new_sound('Recorded UE footsteps',data['audio_file'],channel=4,frame_start=1)
scene.render.ffmpeg.audio_codec='AAC' if has_audio else 'NONE'
scene.render.filepath=str(folder/(data.get('video_name') or ('FirstPerson_ChaseDemo.mp4' if is_player else (('Enemy_'+data['camera_mode'].title()+'_Camera.mp4') if data.get('demo') else ('Kitchen_Enemy_Route.mp4' if kitchen else 'LivingRoom_Enemy_Patrol.mp4')))))
bpy.ops.render.render(animation=True)
(folder/'encoded.json').write_text(json.dumps({'video':scene.render.filepath,'fps':fps,'frames':count,'duration_seconds':count/fps,'size':[scene.render.resolution_x,scene.render.resolution_y],'audio':has_audio},indent=2))
print('PATROL_VIDEO_ENCODED '+scene.render.filepath)
verify=bpy.data.scenes.new('Verify encoded MP4')
movie=verify.sequence_editor_create().strips.new_movie('Encoded demo',scene.render.filepath,channel=1,frame_start=1)
assert movie.frame_duration==count,(movie.frame_duration,count)
verify.render.resolution_x=scene.render.resolution_x;verify.render.resolution_y=scene.render.resolution_y
verify.render.resolution_percentage=100;verify.render.use_sequencer=True
verify.view_settings.view_transform='Standard';verify.view_settings.look='None'
verify.sequencer_colorspace_settings.name='sRGB'
verify.render.image_settings.file_format='PNG'
bpy.context.window.scene=verify
for number in sorted({min(90,count),min(370,count),max(1,count-5)}):
    verify.frame_set(number)
    verify.render.filepath=str(folder/('encoded_preview_%03d.png'%number))
    bpy.ops.render.render(write_still=True,scene=verify.name)
print('PATROL_VIDEO_DECODE_VERIFIED '+str(movie.frame_duration))
if has_audio:
    import aud,numpy as np
    decoded=aud.Sound(scene.render.filepath).data()
    rms=float(np.sqrt(np.mean(decoded.astype(np.float64)**2)))
    assert rms>0.000001,'Encoded audio is silent'
    (folder/'encoded_audio_check.json').write_text(json.dumps({'passed':True,'rms':rms,'decoded_samples':len(decoded)},indent=2))
    print('PATROL_VIDEO_AUDIO_VERIFIED '+str(rms))
