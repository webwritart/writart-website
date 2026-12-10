from flask import Blueprint, render_template, request, redirect, flash, send_file, session, url_for, jsonify, current_app
from flask_login import current_user
from extensions import *
from models.youtube import *
from models.member import *
import pprint as pp
import markdown
from werkzeug.utils import secure_filename
import os, json
from operations.miscellaneous import *
from operations.messenger import *
from datetime import datetime
from collections import defaultdict



youtube = Blueprint('youtube', __name__, static_folder='static', template_folder='templates/youtube')



date_time_now = datetime.now().replace(microsecond=0)

@youtube.route('/', methods=['GET', 'POST'])
def home():
    admin = db.session.query(Role).filter_by(name='admin').one_or_none()
    youtube_img_creator = db.session.query(Role).filter_by(name='youtube_img_creator').one_or_none()
    youtube_seo_manager = db.session.query(Role).filter_by(name='youtube_seo_manager').one_or_none()
    youtube_admin = db.session.query(Role).filter_by(name='youtube_admin').one_or_none()
    project_dict = {}
    current_scene_shot_tuple = ()
    display_video = None
    creatives_upload_scene_no = ''
    creatives_upload_shot_no = ''
    current_creatives_upload_scene_shot_tuple = ()
    current_creatives_upload_scene_shot_data_tuple = ()
    upload_images_form_top_bar_data_tuple = ()

    def get_project_dict_data(data, key, scene_no, shot_no):
        return next(
            (
                shot.get(key)
                for scene in data.get("storyboard_scenes", [])
                if str(scene.get("scene")) == str(scene_no)
                for shot in scene.get("shots", [])
                if str(shot.get("shot")) == str(shot_no)
            ),
            None
        )

    
    if not current_user.is_authenticated:
        return redirect(url_for('account.login'))
    else:
        if youtube_img_creator in current_user.role or youtube_admin in current_user.role or youtube_seo_manager in current_user.role:
            def find_missing_creative(current_video):
                scene_shot_list_with_creatives = []
                scene_no_list = [int(a.scene) for a in current_video.storyboard_scenes]
                if len(scene_no_list) > 0:
                    scene_no_list.sort()
                    for scene in scene_no_list:
                        scene_obj = [a for a in current_video.storyboard_scenes if a.scene == str(scene)][0] 
                        shot_no_list = [a.shot for a in scene_obj.shots]
                        if len(shot_no_list) > 0:
                            sorted_shot_no_list = excel_sort(shot_no_list)
                            for shot in sorted_shot_no_list:
                                shot_obj = [a for a in scene_obj.shots if a.shot == shot][0]
                                creative_uploads = [a for a in shot_obj.creatives]

                                if len(creative_uploads) > 0:
                                    scene_shot_list_with_creatives.append((scene, shot, scene_obj, shot_obj))
                last_scene_no, last_shot_no, last_scene_obj, last_shot_obj = scene_shot_list_with_creatives[-1]
                last_scene_all_shot_no_list = [a.shot for a in last_scene_obj.shots]
                default_shot_no = next_shot_number_single_shot_input(last_shot_no)
                if default_shot_no not in last_scene_all_shot_no_list:
                    default_scene_no = str(int(last_scene_no) + 1)
                    if default_scene_no in scene_no_list:
                        default_shot_no = 'A'
                    else:
                        default_scene_no = str(last_scene_no)
                        default_shot_no = last_shot_no
                else:
                    default_scene_no = str(last_scene_no)
                default_scene_obj = [a for a in current_video.storyboard_scenes if a.scene == default_scene_no][0]
                return (default_scene_no, default_shot_no, default_scene_obj)
                
            global first_channel, first_video
            channels = []
            default_video_dict = {}
            default_vid_uuid_name_list = []
            all_channels = db.session.query(YoutubeChannel).all()
            for c in all_channels:
                uuid = c.uuid
                name = c.channel_name
                channels.append((uuid, name))
            # ---------------------------------------------- SELECT CURRENT VIDEO ------------------------------------------------------
            all_channel_videos = [video for channel in all_channels for video in channel.videos]
            current_video_option_list = [(v.uuid, v.temp_title) for v in all_channel_videos]

            # ----------------------------------------------------------------------------------------------------------------------------
            current_video_exists = False
            if len(channels) > 0:
                channel_list_with_pending_videos_and_componenets = [a for a in db.session.query(YoutubeChannel).all() if len([b for b in a.videos if (b.status=='pending' or b.status=='in-progress')]) > 0]

                try:
                    if request.args.get('project_uuid'):
                        current_video_uuid = request.args.get('project_uuid')
                    else:
                        current_video_uuid = [a.value for a in current_user.tools if a.key == 'current_video_uuid'][0]

                    if current_video_uuid:
                        current_video_exists = True
                except Exception as e:
                    p(f"finding current video exist status error : {e}")  # print(e)
                if current_video_exists:
                    current_video = db.session.query(YoutubeVideo).filter_by(uuid=current_video_uuid).scalar()
                    display_video = current_video

                if len(channel_list_with_pending_videos_and_componenets) > 0:
                    default_channel = db.session.query(YoutubeChannel).filter_by(id=int(db.session.query(Tools).filter_by(keyword='default_channel_id').scalar().data)).scalar()
                    for v in default_channel.videos:
                        if len([a for a in v.components if a.component_type == 'video_id']) == 0:
                            if v.status == 'pending' or v.status == 'in-progress':
                                if len(v.components) > 0:
                                    default_vid_uuid_name_list.append((v.uuid, v.temp_title))
                    default_vid_uuid_name_list.reverse()
                    if len(default_channel.videos) > 0:
                        first_video = default_channel.videos[0]
                        display_video = first_video
                    try:
                        first_dialogue_narration = [a.text for a in first_video.components if a.component_type == 'dialogue_&_narration'][0]
                    except:
                        first_dialogue_narration = ''
                    try:
                        first_img_vid_instruction = [a.text for a in first_video.components if a.component_type == 'img_vid_instruction'][0]
                    except:
                        first_img_vid_instruction = ''
                    try:
                        first_thumbnail_instruction = [a.text for a in first_video.components if a.component_type == 'thumbnail_instruction'][0]
                    except:
                        first_thumbnail_instruction = ''
                    try:
                        first_youtube_card_instruction = [a.text for a in first_video.components if a.component_type == 'youtube_card_instruction'][0]
                    except:
                        first_youtube_card_instruction = ''

                    default_video_dict['vid_uuid_name_list'] = default_vid_uuid_name_list

                    video_scene_shot_list = []
                    if current_video_exists:
                        for scene in current_video.storyboard_scenes:
                            for shot in scene.shots:
                                video_scene_shot_list.append((scene.scene + '-' + shot.shot))
                        default_video_dict['shot_list'] = video_scene_shot_list
                        default_video_dict['stages'] = [a.stage for a in current_video.stages]
                        default_video_dict['scenes'] = [a.scene for a in current_video.storyboard_scenes]
                        project_dict = current_video.to_dict()

                        try:
                            if len(current_video.storyboard_scenes) > 0:
                                current_scene_no = max([int(a.scene) for a in current_video.storyboard_scenes])
                                current_scene_obj = [a for a in current_video.storyboard_scenes if a.scene == str(current_scene_no)][0]
                                all_shot_no_list = [a.shot for a in current_scene_obj.shots]
                                current_shot_no = next_shot_number_from_list(all_shot_no_list)
                            else:
                                current_scene_no = '1'
                                current_shot_no = 'A'
                            current_scene_shot_tuple = (current_scene_no, current_shot_no)

                        except Exception as e:
                            p(e)

                        total_shots = 0
                        shots_done = 0
                        total_scenes = 0
                        last_scene_shot = ''
                        for a in current_video.storyboard_scenes:
                            total_scenes += 1
                            for b in a.shots:
                                total_shots += 1
                                if len(b.creatives) != 0:
                                    shots_done += 1
                                last_scene_shot = f"{a.scene}-{b.shot}"
                        upload_images_form_top_bar_data_tuple = (total_scenes, total_shots, shots_done, last_scene_shot)

                        
                        current_creatives_upload_scene_shot_tuple = find_missing_creative(current_video)

                        # if not current_creatives_upload_scene_shot_tuple:
                        #     if len(current_video.storyboard_scenes) > 0:
                        #         last_scene_obj_tuple = [(a.scene, a) for a in current_video.storyboard_scenes if a.scene == str(max([int(a.scene) for a in current_video.storyboard_scenes]))][0]
                        #         last_scene = last_scene_obj_tuple[0]
                        #         last_scene_obj = last_scene_obj_tuple[1]
                        #         last_shot = [a.shot for a in last_scene_obj.shots if a.shot == excel_sort([a.shot for a in last_scene_obj.shots])[-1]][0]
                        #         current_creatives_upload_scene_shot_tuple = (last_scene, last_shot, last_scene_obj)
                    
                    else:
                        current_video = db.session.query(YoutubeVideo).filter_by(uuid=int(current_video_uuid)).scalar()
                        for scene in current_video.storyboard_scenes:
                            for shot in scene.shots:
                                video_scene_shot_list.append((scene.scene + '-' + shot.shot))
                        default_video_dict['shot_list'] = video_scene_shot_list
                        default_video_dict['stages'] = [a.stage for a in first_video.stages]
                        project_dict = first_video.to_dict()
                        try:
                            if len(first_video.storyboard_scenes) > 0:
                                current_scene_no = max([int(a.scene) for a in first_video.storyboard_scenes])
                                current_scene_obj = [a for a in first_video.storyboard_scenes if a.scene == str(current_scene_no)][0]
                                all_shot_no_list = [a.shot for a in current_scene_obj.shots]
                                current_shot_no = next_shot_number_from_list(all_shot_no_list)
                            else:
                                current_scene_no = '1'
                                current_shot_no = 'A'
                            current_scene_shot_tuple = (current_scene_no, current_shot_no)
                        except Exception as e:
                            p(e)
                        current_creatives_upload_scene_shot_tuple = find_missing_creative(first_video)
                        # if not current_creatives_upload_scene_shot_tuple:
                        #     if len(first_video.storyboard_scenes) > 0:
                        #         last_scene_obj_tuple = [(a.scene, a) for a in first_video.storyboard_scenes if a.scene == str(max([int(a.scene) for a in first_video.storyboard_scenes]))][0]
                        #         last_scene = last_scene_obj_tuple[0]
                        #         last_scene_obj = last_scene_obj_tuple[1]
                        #         last_shot = [a.shot for a in last_scene_obj.shots if a.shot == excel_sort([a.shot for a in last_scene_obj.shots])[-1]][0]
                        #         current_creatives_upload_scene_shot_tuple = (last_scene, last_shot, last_scene_obj)
                    
                    if current_video_exists:
                        default_video_dict['temp_title'] = current_video.temp_title
                        default_video_dict['category'] = current_video.category
                        try:
                            current_video_yt_title_revisions = [a for a in current_video.components if a.component_type == 'yt_title'][0].revisions
                            if len(current_video_yt_title_revisions) > 0:
                                current_video_yt_last_revision_no = max([float(a.version) for a in current_video_yt_title_revisions])
                                current_video_yt_title = [a.text for a in current_video_yt_title_revisions if a.version == str(current_video_yt_last_revision_no)][0]
                            else:
                                current_video_yt_title = [a.text for a in current_video.components if a.component_type == 'yt_title'][0]
                        except:
                            current_video_yt_title = ''
                        default_video_dict['yt_title'] = current_video_yt_title
                        try:
                            current_video_yt_description_revisions = [a for a in current_video.components if a.component_type == 'yt_description'][0].revisions
                            if len(current_video_yt_description_revisions) > 0:
                                current_video_yt_last_revision_no = max([float(a.version) for a in current_video_yt_description_revisions])
                                current_video_yt_description = [a.text for a in current_video_yt_description_revisions if a.version == str(current_video_yt_last_revision_no)][0]
                            else:
                                current_video_yt_description = [a.text for a in current_video.components if a.component_type == 'yt_description'][0]
                        except:
                            current_video_yt_description = ''
                        default_video_dict['yt_description'] = current_video_yt_description
                        try:
                            current_video_yt_tags_revisions = [a for a in current_video.components if a.component_type == 'yt_tags'][0].revisions
                            if len(current_video_yt_tags_revisions) > 0:
                                current_video_yt_last_revision_no = max([float(a.version) for a in current_video_yt_tags_revisions])
                                current_video_yt_tags = [a.text for a in current_video_yt_tags_revisions if a.version == str(current_video_yt_last_revision_no)][0]
                            else:
                                current_video_yt_tags = [a.text for a in current_video.components if a.component_type == 'yt_tags'][0]
                        except:
                            current_video_yt_tags = ''
                        default_video_dict['yt_tags'] = current_video_yt_tags
                        try:
                            default_video_dict['dialogue_narration'] = markdown.markdown([a.text for a in current_video.components if a.component_type == 'dialogue_&_narration'][0]).replace('\n', '<br>')
                        except:
                            default_video_dict['dialogue_narration'] = ''
                        try:
                            default_video_dict['dialogue_narration'] = markdown.markdown([a.text for a in current_video.components if a.component_type == 'dialogue_&_narration'][0]).replace('\n', '<br>')
                        except:
                            default_video_dict['dialogue_narration'] = ''
                        default_video_dict['voice_recordings'] = [a.file_path for a in current_video.components if a.component_type == 'voice_recording']
                        try:
                            default_video_dict['img_vid_instruction'] = markdown.markdown([a.text for a in current_video.components if a.component_type == 'img_vid_instruction'][0]).replace('\n', '<br>')
                        except:
                            default_video_dict['img_vid_instruction'] = ''
                        try:
                            default_video_dict['thumbnail_instruction'] = markdown.markdown([a.text for a in current_video.components if a.component_type == 'thumbnail_instruction'][0]).replace('\n', '<br>')
                        except:
                            default_video_dict['thumbnail_instruction'] = ''
                        try:
                            default_video_dict['youtube_card_instruction'] = markdown.markdown([a.text for a in current_video.components if a.component_type == 'youtube_card_instruction'][0]).replace('\n', '<br>')
                        except:
                            default_video_dict['youtube_card_instruction'] = ''
                        default_video_dict['video_uuid'] = current_video.uuid
                    else:
                        default_video_dict['temp_title'] = first_video.temp_title
                        default_video_dict['category'] = first_video.category
                        try:
                            first_video_yt_title_revisions = [a for a in first_video.components if a.component_type == 'yt_title'][0].revisions
                            if len(first_video_yt_title_revisions) > 0:
                                first_video_yt_last_revision_no = max([float(a.version) for a in first_video_yt_title_revisions])
                                first_video_yt_title = [a.text for a in first_video_yt_title_revisions if a.version == str(first_video_yt_last_revision_no)][0]
                            else:
                                first_video_yt_title = [a.text for a in first_video.components if a.component_type == 'yt_title'][0]
                        except:
                            first_video_yt_title = ''

                        default_video_dict['yt_title'] = first_video_yt_title
                        try:
                            first_video_yt_description_revisions = [a for a in first_video.components if a.component_type == 'yt_description'][0].revisions
                            if len(first_video_yt_description_revisions) > 0:
                                first_video_yt_last_revision_no = max([float(a.version) for a in first_video_yt_description_revisions])
                                first_video_yt_description = [a.text for a in first_video_yt_description_revisions if a.version == str(first_video_yt_last_revision_no)][0]
                            else:
                                first_video_yt_description = [a.text for a in first_video.components if a.component_type == 'yt_description'][0]
                        except:
                            first_video_yt_description = ''
                        default_video_dict['yt_description'] = first_video_yt_description
                        try:
                            first_video_yt_tags_revisions = [a for a in first_video.components if a.component_type == 'yt_tags'][0].revisions
                            if len(first_video_yt_tags_revisions) > 0:
                                first_video_yt_last_revision_no = max([float(a.version) for a in first_video_yt_tags_revisions])
                                first_video_yt_tags = [a.text for a in first_video_yt_tags_revisions if a.version == str(first_video_yt_last_revision_no)][0]
                            else:
                                first_video_yt_tags = [a.text for a in first_video.components if a.component_type == 'yt_tags'][0]
                        except:
                            first_video_yt_tags = ''
                        default_video_dict['yt_tags'] = first_video_yt_tags
                        try:
                            default_video_dict['dialogue_narration'] = markdown.markdown(first_dialogue_narration).replace('\n', '<br>')
                        except:
                            default_video_dict['dialogue_narration'] = first_dialogue_narration
                        try:
                            first_voice_recording_list = []
                            first_voice_recordings = [a.file_path for a in first_video.components if a.component_type == 'voice_recording']
                            for f in first_voice_recordings:
                                first_voice_recording_list.append(f)
                        except:
                            first_voice_recordings = ''
                        default_video_dict['voice_recordings'] = first_voice_recording_list
                        default_video_dict['video_uuid'] = first_video.uuid
                        try:
                            default_video_dict['img_vid_instruction'] = markdown.markdown(first_img_vid_instruction).replace('\n', '<br>')
                        except:
                            default_video_dict['img_vid_instruction'] = first_img_vid_instruction
                        try:
                            default_video_dict['thumbnail_instruction'] = markdown.markdown(first_thumbnail_instruction).replace('\n', '<br>')
                        except:
                            default_video_dict['thumbnail_instruction'] = first_thumbnail_instruction
                        try:
                            default_video_dict['youtube_card_instruction'] = markdown.markdown(first_youtube_card_instruction).replace('\n', '<br>')
                        except:
                            default_video_dict['youtube_card_instruction'] = first_youtube_card_instruction
                    if current_creatives_upload_scene_shot_tuple:
                        current_creatives_scene_obj = current_creatives_upload_scene_shot_tuple[2]
                        current_creatives_shot_obj = [a for a in current_creatives_scene_obj.shots if a.shot == current_creatives_upload_scene_shot_tuple[1]][0]
                        current_creatives_shot_img = current_creatives_shot_obj.storyboard_img_path
                        current_creatives_shot_camera_direction = current_creatives_shot_obj.frame_direction
                        current_creatives_shot_direction = current_creatives_shot_obj.creative_direction
                        current_creatives_shot_narration_dialogue = current_creatives_shot_obj.dialogue_narration
                        current_creatives_shot_type = current_creatives_shot_obj.shot_type
                        creatives_list = [(a.media_type, a.media_path) for a in current_creatives_shot_obj.creatives]
                        current_creatives_upload_scene_shot_data_tuple = (current_creatives_upload_scene_shot_tuple[0], 
                                                                          current_creatives_upload_scene_shot_tuple[1], 
                                                                          current_creatives_shot_img, 
                                                                          current_creatives_shot_camera_direction, 
                                                                          current_creatives_shot_direction, 
                                                                          current_creatives_shot_narration_dialogue, 
                                                                          current_creatives_shot_type, 
                                                                          current_creatives_shot_obj.uuid, 
                                                                          creatives_list)
                    else:
                        current_creatives_upload_scene_shot_data_tuple = (None, None, None, None, None, None, None, None, None)
                else:
                    default_video_dict = {}
            
            if request.method == 'POST' and request.is_json:
                data = request.get_json()
                if data['type'] == 'show-storyboard':
                    video_uuid = data['video_uuid']
                    video_obj = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
                    temp_title = video_obj.temp_title
                    this_project_dict = video_obj.to_dict()
                    
                    storyboard_scene_shot_dict = {}
                    for scene in this_project_dict['storyboard_scenes']:
                        for shot in scene['shots']:
                            ss = scene['scene'] + '-' + shot['shot']
                            c_d = shot['frame_direction']
                            d = shot['creative_direction']
                            d_n = shot['dialogue_narration']
                            drawing = shot['storyboard_img_path']
                            storyboard_scene_shot_dict[ss] = {
                                'ss': ss,
                                'camera_direction': c_d,
                                'creative_direction': d,
                                'dialogue_narration': d_n,
                                'drawing': drawing
                            }
                    
                    return jsonify(status= 'success', project_dict= storyboard_scene_shot_dict, title= temp_title)
                
                if data['type'] == 'get_img_upload_shot_data':
                    video_uuid = data['video_uuid']
                    current_scene = data['current_scene']
                    current_shot = data['current_shot']
                    subtype = data['subtype']
                    scene = None
                    shot = None
                    shot_uuid = None
                    p('---------------------------------')
                    p(f"current shot {current_shot}")
                    p("---------------------------------")

                    video_obj = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
                    scene_list = [a.scene for a in video_obj.storyboard_scenes]
                    current_scene_obj = [a for a in video_obj.storyboard_scenes if a.scene == current_scene][0]
                    current_scene_shot_list = [a.shot for a in current_scene_obj.shots]
                    this_project_dict = video_obj.to_dict()


                    if subtype == 'next':
                        if next_shot_number_single_shot_input(current_shot) in current_scene_shot_list:
                            scene = current_scene
                            shot = next_shot_number_single_shot_input(current_shot)
                            try:
                                shot_uuid = [b for b in [a for a in video_obj.storyboard_scenes if a.scene == scene][0].shots if b.shot == shot][0].uuid
                            except Exception as e:
                                p(e)

                        else:
                            if str(int(current_scene) + 1) in scene_list:
                                scene = str(int(current_scene) + 1)
                                shot = 'A'
                                try:
                                    shot_uuid = [b for b in [a for a in video_obj.storyboard_scenes if a.scene == scene][0].shots if b.shot == 'A'][0].uuid
                                except Exception as e:
                                    p(e)
                            else:
                                return jsonify(message='No more shots')
                                

                    elif subtype == 'previous':
                        if previous_shot_number_single_shot_input(current_shot) in current_scene_shot_list:
                            p(f"previous shot : {previous_shot_number_single_shot_input(current_shot)}")
                            
                            scene = current_scene
                            shot = previous_shot_number_single_shot_input(current_shot)
                            
                            try:
                                shot_uuid = [b for b in [a for a in video_obj.storyboard_scenes if a.scene == scene][0].shots if b.shot == shot][0].uuid
                            except Exception as e:
                                p(e)

                        else:
                            p(f"Previous shot not in the scene shot list")
                            if str(int(current_scene) - 1) in scene_list:
                                scene = str(int(current_scene) - 1)
                                shot = max([a.shot for a in [a for a in video_obj.storyboard_scenes if a.scene == scene][0].shots])
                                try:
                                    shot_uuid = [b for b in [a for a in video_obj.storyboard_scenes if a.scene == scene][0].shots if b.shot == 'A'][0].uuid
                                except Exception as e:
                                    p(e)
                            else:
                                return jsonify(message='This is the first shot')
                    shot_id = [b for b in [a for a in video_obj.storyboard_scenes if a.scene == scene][0].shots if b.shot == shot][0].id
                    shot_creatives_list = [(a.media_type, a.media_path) for a in db.session.query(YoutubeVideoCreative).filter_by(youtube_video_shot_id=shot_id).all()]

                    upload_media_next_shot_data_dict = {
                        'video_uuid': video_uuid,
                        'shot_uuid': shot_uuid,
                        'scene': scene,
                        'shot': shot,
                        'shot_storyboard_img': get_project_dict_data(this_project_dict, "storyboard_img_path", scene, shot),
                        'shot_type': get_project_dict_data(this_project_dict, "shot_type", scene, shot),
                        'camera_direction': get_project_dict_data(this_project_dict, "frame_direction", scene, shot),
                        'direction': get_project_dict_data(this_project_dict, "creative_direction", scene, shot),
                        'narration_dialogue': get_project_dict_data(this_project_dict, "dialogue_narration", scene, shot),
                        'creatives_list': shot_creatives_list,

                    }
                    return jsonify(upload_media_next_shot_data_dict)
                
                if data['type'] == 'save_storyboard_shot':
                    video_uuid = data['video_uuid']
                    video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
                    channel_id = video.channel_id
                    video_id = video.id
                    scene = data['scene']
                    shot = data['shot']
                    shot_type = data['shot_type']
                    camera_direction = data['camera_direction']
                    narration_dialogue = data['narration_dialogue']
                    direction = data['direction']
                    drawing_data = data['drawing_data']

                    if narration_dialogue[-1] == '.':
                        narration_dialogue = '. . . ' + narration_dialogue
                    else:
                        narration_dialogue = '. . . ' + narration_dialogue + '. . .'

                    drawing_data = drawing_data.split(',', 1)[1]
                    drawing_bytes = base64.b64decode(drawing_data)

                    save_base_path = f"./static/files/youtube/{channel_id}/{video_id}/storyboard_images/"
                    os.makedirs(save_base_path, exist_ok=True)
                    file_name = f"{scene}-{shot}.png"
                    file_path = os.path.join(save_base_path, file_name)

                    with open(file_path, 'wb') as f:
                        f.write(drawing_bytes)

                    existing_scene = [a for a in video.storyboard_scenes if a.scene == scene]
                    if len(existing_scene) > 0:
                        existing_scene_object = existing_scene[0]
                    else:
                        scene_uuid = ''
                        existing_scene_uuid = [a.uuid for a in db.session.query(YoutubeVideoStoryboardScene).all()]
                        scene_uuid = create_uuid(existing_scene_uuid, 9)
                        entry = YoutubeVideoStoryboardScene (
                            uuid=scene_uuid,
                            scene=scene,
                            youtube_video_id=video_id
                        )
                        db.session.add(entry)
                        db.session.commit()

                        existing_scene_object = db.session.query(YoutubeVideoStoryboardScene).filter_by(uuid=scene_uuid).scalar()
                    
                    # Save Shot to database
                    shot_uuid = ''
                    existing_shot_uuid_list = [a.uuid for a in db.session.query(YoutubeVideoStoryboardShot).all()]
                    shot_uuid = create_uuid(existing_shot_uuid_list, 9)

                    entry = YoutubeVideoStoryboardShot (
                        uuid=shot_uuid,
                        shot=shot,
                        storyboard_img_path=file_path[1:],
                        dialogue_narration=narration_dialogue,
                        frame_direction=camera_direction,
                        creative_direction=direction,
                        shot_type=shot_type,
                        youtube_video_storyboard_scene_id=existing_scene_object.id
                    )
                    db.session.add(entry)
                    db.session.commit()
                    
                    return jsonify(f"{scene}-{shot} saved successfully!")
                
                if data['type'] == 'get_task_details':
                    task_uuid = data['task_uuid']
                    task = db.session.query(YoutubeVideoCreative).filter_by(uuid=task_uuid).scalar()
                    shot = task.shot
                    scene = shot.scene
                    ss = f"{scene.scene}-{shot.shot}"
                    task_type = task.media_type
                    temp_title = task.shot.scene.video.temp_title
                    assigned_to_name = db.session.query(Member).filter_by(uuid=int(task.assigned_to_uuid)).scalar().name
                    try:
                        last_assigned = db.session.query(Member).filter_by(uuid=int(task.last_assigned)).scalar().name
                    except:
                        last_assigned = ''
                    file_path = ''
                    file_text = ''
                    feedback = ''
                    # if task_type == 'image':
                    if len(task.revisions) > 0:
                        last_revision_no = max([float(a.version) for a in task.revisions])
                        file_path = [a.file_path for a in task.revisions if a.version == str(last_revision_no)][0]
                        all_revision_no_descending_order = sorted([float(a.version) for a in task.revisions], reverse=True)
                        run = True
                        count = 0
                        version_count = len(all_revision_no_descending_order)
                        while run:
                            for i in all_revision_no_descending_order:
                                count += 1
                                version_text = [a.text for a in task.revisions if a.version == str(i)][0]
                                if version_text:
                                    file_text = version_text
                                    run = False
                                    break
                                else:
                                    if count == version_count:
                                        run = False                                
                        if not file_text:
                            file_text = task.text

                        feedback_run = True
                        feedback_count = 0
                        while feedback_run:
                            for i in all_revision_no_descending_order:
                                feedback_count += 1
                                feedback_text = [a.feedback for a in task.revisions if a.version == str(i)][0]
                                if feedback_text:
                                    feedback = feedback_text
                                    feedback_run = False
                                    break
                                else:
                                    if feedback_count == version_count:
                                        feedback_run = False
                        if not feedback:
                            feedback = task.feedback
                    else:
                        file_path = task.media_path
                        file_text = task.text
                        feedback = task.feedback
                    task_dict = {
                        'uuid': task.uuid,
                        'component_type': task_type,
                        'temp_title': temp_title,
                        'ss': ss,
                        'file_path': file_path,
                        'text': file_text,
                        'feedback': feedback,
                        'assigned_to_name': assigned_to_name,
                        'last_assigned': last_assigned,
                    }
                    return jsonify(task_dict=task_dict)
                    
                    # elif task_type == 'video':
                    #     task_dict = {
                    #         'uuid': task.uuid,
                    #         'component_type': task_type,
                    #         'temp_title': task.temp_title,
                    #     }
                    #     return jsonify('success')
                if data['type'] == 'get_seo_task_details':
                    task_uuid = data['task_uuid']
                    task = db.session.query(YoutubeVideo).filter_by(uuid=task_uuid).scalar()
                    try:
                        yt_title = [a.text for a in task.components if a.component_type == 'yt_title'][0]
                    except:
                        yt_title = ''
                    try:
                        yt_description = [a.text for a in task.components if a.component_type == 'yt_description'][0]
                    except:
                        yt_description = ''
                    try:
                        yt_tags = [a.text for a in task.components if a.component_type == 'yt_tags'][0]
                    except:
                        yt_tags = ''
                    seo_task_dict = {
                        'uuid': task.uuid,
                        'temp_title': task.temp_title,
                        'yt_title': yt_title,
                        'yt_description': yt_description,
                        'yt_tags': yt_tags
                    }
                    pp.pprint(seo_task_dict)
                    return jsonify(seo_task_dict=seo_task_dict)
                
                if data['type'] == 'select_channel':
                    channel_uuid = data['channel_uuid']
                    video_list = []
                    channel_videos = db.session.query(YoutubeChannel).filter_by(uuid=channel_uuid).scalar().videos
                    for c in channel_videos:
                        video_list.append((c.uuid, c.temp_title))
                    return jsonify(video_list=video_list)
                if data['type'] == 'select_video':
                    current_scene_shot_tuple = ()
                    creatives_upload_scene_no = ''
                    creatives_upload_shot_no = ''
                    current_creatives_upload_scene_shot_tuple = ()
                    current_creatives_upload_scene_shot_data_tuple = ()

                    

                    video_uuid = data['video_uuid']
                    video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
                    video_temp_title = video.temp_title
                    video_category = video.category
                    video_components = video.components
                    stages = [a.stage for a in video.stages]
                    vid_dict = {}
                    dialogue_narration = ''
                    voice_recordings = []
                    thumbnail_instruction = ''
                    youtube_card_instruction = ''
                    yt_title = ''
                    yt_description = ''
                    yt_tags = ''
                    video_yt_id = ''

                    try:
                        if len(video.storyboard_scenes) > 0:
                            current_scene_no = max([int(a.scene) for a in video.storyboard_scenes])
                            current_scene_obj = [a for a in video.storyboard_scenes if a.scene == str(current_scene_no)][0]
                            all_shot_no_list = [a.shot for a in current_scene_obj.shots]
                            current_shot_no = next_shot_number_from_list(all_shot_no_list)
                        else:
                            current_scene_no = '1'
                            current_shot_no = 'A'
                        current_scene_shot_tuple = (current_scene_no, current_shot_no)
                    except Exception as e:
                        p(e)
# -------------------------------------------------------- CREATIVES --------------------------------------------------
                    def find_missing_creative(video):
                        scene_no_list = [int(a.scene) for a in video.storyboard_scenes]
                        if len(scene_no_list) > 0:
                            scene_no_list.sort()
                            for scene in scene_no_list:
                                scene_obj = [a for a in video.storyboard_scenes if a.scene == str(scene)][0]
                                shot_no_list = [a.shot for a in scene_obj.shots]
                                if len(shot_no_list) > 0:
                                    sorted_shot_no_list = excel_sort(shot_no_list)
                                    for shot in sorted_shot_no_list:
                                        shot_obj = [a for a in scene_obj.shots if a.shot == shot][0]
                                        creative_uploads = [a for a in shot_obj.creatives]

                                        if not creative_uploads:
                                            return (scene, shot)
                    current_creatives_upload_scene_shot_tuple = find_missing_creative(video)
                    # if not current_creatives_upload_scene_shot_tuple:
                    #     if len(video.storyboard_scenes) > 0:
                    #         last_scene_no_obj_tuple = [(a.scene, a) for a in video.storyboard_scenes if a.scene == str(max([int(a.scene) for a in video.storyboard_scenes]))][0]
                    #         last_scene_no = last_scene_no_obj_tuple[0]
                    #         last_scene_obj = last_scene_no_obj_tuple[1]
                    #         last_shot = [a.shot for a in last_scene_obj.shots if a.shot == excel_sort([a.shot for a in last_scene_obj.shots])[-1]][0]
                            # current_creatives_upload_scene_shot_tuple = (last_scene_no, last_shot)
                    if current_creatives_upload_scene_shot_tuple:
                        current_creatives_scene_obj = [a for a in video.storyboard_scenes if a.scene == str(current_creatives_upload_scene_shot_tuple[0])][0]
                        current_creatives_shot_obj = [s for s in current_creatives_scene_obj.shots if s.shot == current_creatives_upload_scene_shot_tuple[1]][0]
                        current_creatives_shot_img = current_creatives_shot_obj.storyboard_img_path
                        current_creatives_shot_camera_direction = current_creatives_shot_obj.frame_direction
                        current_creatives_shot_direction = current_creatives_shot_obj.creative_direction
                        current_creatives_shot_narration_dialogue = current_creatives_shot_obj.dialogue_narration
                        current_creatives_shot_type = current_creatives_shot_obj.shot_type
                        creatives_list = [(a.media_type, a.media_path) for a in current_creatives_shot_obj.creatives]
                        current_creatives_upload_scene_shot_data_tuple = (current_creatives_upload_scene_shot_tuple[0], 
                                                                            current_creatives_upload_scene_shot_tuple[1], 
                                                                            current_creatives_shot_img, 
                                                                            current_creatives_shot_camera_direction, 
                                                                            current_creatives_shot_direction, 
                                                                            current_creatives_shot_narration_dialogue, 
                                                                            current_creatives_shot_type, 
                                                                            current_creatives_shot_obj.uuid, 
                                                                            creatives_list)
                    for c in video_components:
                        if c.component_type == 'dialogue_&_narration':
                            dialogue_narration = c.text
                        elif c.component_type == 'voice_recording':
                            voice_recordings.append(c.file_path)
                        elif c.component_type == 'thumbnail_instruction':
                            thumbnail_instruction = c.text
                        elif c.component_type == 'youtube_card_instruction':
                            youtube_card_instruction = c.text
                        elif c.component_type == 'yt_title':
                            yt_title_revisions = c.revisions
                            if len(yt_title_revisions) > 0:
                                yt_last_revision_no = max([float(a.version) for a in yt_title_revisions])
                                yt_title = [a.text for a in yt_title_revisions if a.version == str(yt_last_revision_no)][0]
                            else:
                                yt_title = c.text
                        elif c.component_type == 'yt_description':
                            yt_description_revisions = c.revisions
                            if len(yt_description_revisions) > 0:
                                yt_last_revision_no = max([float(a.version) for a in yt_description_revisions])
                                yt_description = [a.text for a in yt_description_revisions if a.version == str(yt_last_revision_no)][0]
                            else:
                                yt_description = c.text
                        elif c.component_type == 'yt_tags':
                            yt_tags_revisions = c.revisions
                            if len(yt_tags_revisions) > 0:
                                yt_last_revision_no = max([float(a.version) for a in yt_tags_revisions])
                                yt_tags = [a.text for a in yt_tags_revisions if a.version == str(yt_last_revision_no)][0]
                            else:
                                yt_tags = c.text
                        elif c.component_type == 'video':
                            video_yt_id = c.file_path
                    vid_dict['video_yt_id'] = video_yt_id
                    vid_dict['temp_title'] = video_temp_title
                    vid_dict['category'] = video_category
                    vid_dict['video_uuid'] = video_uuid
                    vid_dict['current_scene_shot_tuple'] = current_scene_shot_tuple
                    vid_dict['currentCreativesUploadSceneShotTuple'] = current_creatives_upload_scene_shot_data_tuple
                    total_shots = 0
                    shots_done = 0
                    total_scenes = 0
                    last_scene_shot = ''
                    for a in video.storyboard_scenes:
                        total_scenes += 1
                        for b in a.shots:
                            total_shots += 1
                            if len(b.creatives) != 0:
                                shots_done += 1
                            last_scene_shot = f"{a.scene}-{b.shot}"
                    upload_images_form_top_bar_data_tuple = (total_scenes, total_shots, shots_done, last_scene_shot)
                    vid_dict['uploadImageFormTopBarDataTuple'] = upload_images_form_top_bar_data_tuple
                    try:
                        vid_dict['dialogue_narration'] = markdown.markdown(dialogue_narration).replace('\n', '<br>')
                    except:
                        vid_dict['dialogue_narration'] = dialogue_narration
                    vid_dict['voice_recordings'] = voice_recordings
                    vid_dict['yt_title'] = yt_title
                    vid_dict['yt_description'] = yt_description
                    vid_dict['yt_tags'] = yt_tags
                    vid_scene_shot_list = []
                    for scene in video.storyboard_scenes:
                        for shot in scene.shots:
                            vid_scene_shot_list.append((scene.scene + '-' + shot.shot))
                    vid_dict['shot_list'] = vid_scene_shot_list
                    # -------------------------------------- Add progress stages -------------------------------------------
                    vid_dict['stages'] = stages
                    try:
                        vid_dict['thumbnail_instruction'] = markdown.markdown(thumbnail_instruction).replace('\n', '<br>')
                    except:
                        vid_dict['thumbnail_instruction'] = thumbnail_instruction
                    try:
                        vid_dict['youtube_card_instruction'] = markdown.markdown(youtube_card_instruction).replace('\n', '<br>')
                    except:
                        vid_dict['youtube_card_instruction'] = youtube_card_instruction
                    return jsonify(vid_dict)


                
                
                if data['type'] == 'select_current_video':
                    video_uuid = data['video_uuid']
                    stored_current_video_count = len([a for a in current_user.tools if a.key == 'current_video_uuid'])
                    if stored_current_video_count > 0:
                        existing_current_video_uuid = [a.value for a in current_user.tools if a.key == 'current_video_uuid'][0]
                        for c in current_user.tools:
                            if c.key == 'current_video_uuid':
                                c.value = video_uuid
                                db.session.commit()
                    else:
                        entry = MemberTools(key='current_video_uuid', value=video_uuid, member_id=current_user.id)
                        db.session.add(entry)
                        db.session.commit()
                    return jsonify(success='success')
            # ----------------------------------------------------- NOTIFICATION ---------------------------------------------------------------
            all_videos = db.session.query(YoutubeVideo).all()

            if youtube_admin in current_user.role:
                pending_reviews = [(a.uuid, a.youtube_video.temp_title, a.component_type) for a in db.session.query(YoutubeVideoComponent).all() if a.approval_status == 'pending']
            else:
                pending_reviews = []
            
            if youtube_img_creator in current_user.role:
                pending_revisions = [(a.uuid, a.shot.scene.video.temp_title, a.media_type) for a in db.session.query(YoutubeVideoCreative).filter_by(assigned_to_uuid=str(current_user.uuid)).all() if a.status == 'revision-required']
            else:
                pending_revisions = []


            pending_seo = []
            if youtube_seo_manager in current_user.role or youtube_admin in current_user.role:
                for v in all_videos:
                    if len([a for a in v.components if a.component_type == 'yt_title']) == 0 or len([a for a in v.components if a.component_type == 'yt_description']) == 0 or len([a for a in v.components if a.component_type == 'yt_tags']) == 0:
                        pending_seo.append((v.uuid, v.category, v.temp_title))
            else:
                pending_seo = []

            edit_seo = []
            if youtube_seo_manager in current_user.role or youtube_admin in current_user.role:
                for v in all_videos:
                    if len([a for a in v.components if a.component_type == 'yt_title']) != 0 and len([a for a in v.components if a.component_type == 'yt_description']) != 0 and len([a for a in v.components if a.component_type == 'yt_tags']) != 0:
                        if len([a.text for a in v.components if a.component_type == 'yt_title'][0]) != 0 and len([a.text for a in v.components if a.component_type == 'yt_description'][0]) != 0 and len([a.text for a in v.components if a.component_type == 'yt_tags'][0]) != 0:
                            edit_seo.append((v.uuid, v.category, v.temp_title))
            else:
                edit_seo = []
            # ----------------------------------------------------- PROJECT DICT ---------------------------------------------------------------

            req_scene = [a for a in project_dict['storyboard_scenes'] if a['scene'] == '1']
            # ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
            current_user_roles = [a.name for a in current_user.role]
            return render_template('youtube.html', current_year=current_year, channels=channels, default_video_dict=default_video_dict, logged_in=current_user.is_authenticated, admin=admin, first_channel=default_channel,
                                current_video_option_list=current_video_option_list, pending_revisions=pending_revisions, pending_reviews=pending_reviews, pending_seo=pending_seo, edit_seo=edit_seo, youtube_img_creator=youtube_img_creator, youtube_seo_manager=youtube_seo_manager, youtube_admin=youtube_admin, current_user_roles=current_user_roles,
                                project_dict=project_dict, current_scene_shot_tuple=current_scene_shot_tuple, current_creatives_upload_scene_shot_data_tuple=current_creatives_upload_scene_shot_data_tuple, upload_images_form_top_bar_data_tuple=upload_images_form_top_bar_data_tuple, current_creatives_upload_scene_shot_tuple=current_creatives_upload_scene_shot_tuple)
        else:
            return render_template('admin_area.html')


@youtube.route('/upload-images-videos', methods=['GET', 'POST'])
def upload_images_videos():
    youtube_admin = db.session.query(Role).filter_by(name='youtube_admin').scalar()
    youtube_img_creator = db.session.query(Role).filter_by(name='youtube_img_creator').scalar()
    youtube_seo_manager = db.session.query(Role).filter_by(name='youtube_seo_manager').scalar()
    if youtube_admin in current_user.role or youtube_img_creator in current_user.role or youtube_seo_manager in current_user.role:
        if request.method == 'POST' and request.is_json:
            data = request.get_json()
            if data['type'] == "go_to_shot":
                shot = data['shot']
                vid_uuid = data['vid_uuid']
                vid_obj = db.session.query(YoutubeVideo).filter_by(uuid=vid_uuid).scalar()
                scene = shot.split('-')[0]
                shot = shot.split('-')[1]
                scene_obj = db.session.query(YoutubeVideoStoryboardScene).filter_by(scene=scene, youtube_video_id=vid_obj.id).scalar()
                shot_obj = db.session.query(YoutubeVideoStoryboardShot).filter_by(shot=shot, youtube_video_storyboard_scene_id=scene_obj.id).scalar()
                creatives = shot_obj.creatives
                storyboard_img_path = shot_obj.storyboard_img_path
                camera_direction = shot_obj.frame_direction
                direction = shot_obj.creative_direction
                dialogue_narration = shot_obj.dialogue_narration
                shot_type = shot_obj.shot_type
                shot_creative_list = [(a.media_type, a.media_path) for a in db.session.query(YoutubeVideoCreative).filter_by(youtube_video_shot_id=shot_obj.id).all()]
                data = {
                    "status":"success",
                    "scene":scene,
                    "shot":shot,
                    "storyboard_img_path":storyboard_img_path,
                    "camera_direction":camera_direction,
                    "direction":direction,
                    "dialogue_narration":dialogue_narration,
                    "shot_type":shot_type,
                    "shot_creative_list":shot_creative_list,
                    "shot_uuid":shot_obj.uuid,
                    "creatives_list":shot_creative_list
                }
                return jsonify(data)

            if data['type'] == "show_pending_shots":
                vid_uuid = data['vid_uuid']
                vid_obj = db.session.query(YoutubeVideo).filter_by(uuid=vid_uuid).scalar()
                pending_shot_list = []
                for scene in vid_obj.storyboard_scenes:
                    for shot in scene.shots:
                        if len(shot.creatives) == 0:
                            pending_shot_list.append((scene.scene + '-' + shot.shot))
                return jsonify(pending_shot_list)
            
        if request.method == 'POST' and request.form.get('type') == 'upload_images_videos':
            files = request.files.getlist('files')
            shot_uuid = request.form.get('shot_uuid')
            text = request.form.get('text')
            video_uuid = request.form.get('video_uuid')
            scene = request.form.get('scene')
            shot = request.form.get('shot')
            video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
            channel_id = video.youtube_channel.id
            video_id = video.id
            shot_id = db.session.query(YoutubeVideoStoryboardShot).filter_by(uuid=shot_uuid).scalar().id

            base_path = f"./static/files/youtube/{channel_id}/{video_id}/creatives/"

            for f in files:
                if f.filename == '':
                    flash('No selected file', 'error')
                    return redirect(request.url)
                mimetype = f.content_type
                if mimetype.startswith('image/'):
                    media_type = 'image'
                elif mimetype.startswith('video/'):
                    media_type = 'video'

                existing_uuid_list = [a.uuid for a in db.session.query(YoutubeVideoCreative).all()]
                uuid = create_uuid(existing_uuid_list, 9)
                file_name_without_extension = f"{scene}-{shot}_{uuid}"
                file_path = save_with_filename_suffix_if_already_exists(base_path, file_name_without_extension, f)[1:]
                entry = YoutubeVideoCreative(
                    uuid=uuid,
                    media_type=media_type,
                    media_path=file_path,
                    text=text,
                    status='pending',
                    date_time=datetime.now().replace(microsecond=0),
                    member_id=current_user.id,
                    youtube_video_shot_id=shot_id
                )
                db.session.add(entry)
            try:
                db.session.commit()
            except Exception as e:
                print(e)
                db.session.rollback()
            total_shots = 0
            shots_done = 0
            total_scenes = 0
            last_scene_shot = ''
            for a in video.storyboard_scenes:
                total_scenes += 1
                for b in a.shots:
                    total_shots += 1
                    if len(b.creatives) != 0:
                        shots_done += 1
                    last_scene_shot = f"{a.scene}-{b.shot}"
            upload_images_form_top_bar_data_tuple = (total_scenes, total_shots, shots_done, last_scene_shot)
            creatives_list = [(a.media_type, a.media_path) for a in db.session.query(YoutubeVideoCreative).filter_by(youtube_video_shot_id=shot_id).all()]
            return jsonify({"creatives_list": creatives_list, "upload_images_form_top_bar_data_tuple": upload_images_form_top_bar_data_tuple})
    else:
        return render_template('admin_area.html')

@youtube.route('/upload-video', methods=['GET', 'POST'])
def upload_video():
    if request.method == 'POST' and request.form.get('type') == 'upload_video':
        video_file = request.files.get('files')
        video_text = request.form.get('text')
        video_uuid = request.form.get('video_uuid')
        scene = request.form.get('scene')
        shot = request.form.get('shot').upper()
        video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
        video_temp_title = video.temp_title
        video_id = video.id
        channel_id = video.channel_id
        channel_name = db.session.query(YoutubeChannel).filter_by(id=channel_id).scalar().channel_name

        base_path = f"./static/files/youtube/{channel_id}/{video_id}/videos/"
        if not os.path.exists(base_path):
            os.makedirs(base_path)
        filename_base = secure_filename(video_file.filename)
        save_path = base_path + filename_base
        video_file.save(save_path)
        existing_uuid_list = [a.uuid for a in db.session.query(YoutubeVideo)]
        uuid = create_uuid(existing_uuid_list, 9)
        entry = YoutubeVideoComponent(
            uuid=uuid,
            component_type='video',
            file_path=save_path[1:],
            approval_status='pending',
            date_time=date_time_now,
            youtube_video_id=video_id,
            member_id=current_user.id,
            scene=scene,
            shot=shot,
            text=video_text
        )
        db.session.add(entry)
        db.session.commit()

        # send email to Leader -----------------------------------------------------
        return jsonify('success')


@youtube.route('/add-title-description-tags', methods=['GET', 'POST'])
def add_title_description_tags():
    def add_title(video_uuid, title):
        video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
        yt_title_stage = db.session.query(YoutubeVideoStage).filter_by(stage='yt_title').scalar()
        try:
            existing_yt_title = [a for a in video.components if a.component_type == 'yt_title'][0]
        except:
            existing_yt_title = None
        if title != '' and existing_yt_title != title:
            try:
                if len(existing_yt_title.revisions) > 0:
                    new_revision_no = f"{(max([float(a.version) for a in existing_yt_title.revisions]) + .1):.1f}"
                else:
                    new_revision_no = 1.1

                existing_uuid = [a.uuid for a in db.session.query(YoutubeVideoComponentRevision)]
                uuid = create_uuid(existing_uuid, 9)
                entry = YoutubeVideoComponentRevision(
                    uuid=uuid,
                    version=str(new_revision_no),
                    date_time=date_time_now,
                    text=title,
                    youtube_video_component_id=existing_yt_title.id,
                    member_id=current_user.id,
                )
                db.session.add(entry)
                if yt_title_stage not in video.stages:
                    video.stages.append(yt_title_stage)

            except Exception as e:
                p(e)
                existing_uuid_list = [a.uuid for a in db.session.query(YoutubeVideoComponent)]
                uuid = create_uuid(existing_uuid_list, 9)
                entry = YoutubeVideoComponent(
                    uuid=uuid,
                    component_type='yt_title',
                    text=title,
                    approval_status='pending',
                    date_time=date_time_now,
                    youtube_video_id=video.id,
                    member_id=current_user.id,
                )
                db.session.add(entry)
                if yt_title_stage not in video.stages:
                    video.stages.append(yt_title_stage)
            db.session.commit()

    def add_description(video_uuid, description):
        video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
        yt_description_stage = db.session.query(YoutubeVideoStage).filter_by(stage='yt_description').scalar()
        if description != '':
            try:
                existing_yt_description = [a for a in video.components if a.component_type == 'yt_description'][0]
                if len(existing_yt_description.revisions) > 0:
                    new_revision_no = f"{(max([float(a.version) for a in existing_yt_description.revisions]) + .1):.1f}"
                else:
                    new_revision_no = 1.1

                existing_uuid = [a.uuid for a in db.session.query(YoutubeVideoComponentRevision)]
                uuid = create_uuid(existing_uuid, 9)
                entry = YoutubeVideoComponentRevision(
                    uuid=uuid,
                    version=str(new_revision_no),
                    date_time=date_time_now,
                    text=description,
                    youtube_video_component_id=existing_yt_description.id,
                    member_id=current_user.id,
                )
                db.session.add(entry)
                if yt_description_stage not in video.stages:
                    video.stages.append(yt_description_stage)

            except Exception as e:
                p(e)
                existing_uuid_list = [a.uuid for a in db.session.query(YoutubeVideoComponent)]
                uuid = create_uuid(existing_uuid_list, 9)
                entry = YoutubeVideoComponent(
                    uuid=uuid,
                    component_type='yt_description',
                    text=description,
                    approval_status='pending',
                    date_time=date_time_now,
                    youtube_video_id=video.id,
                    member_id=current_user.id,
                )
                db.session.add(entry)
                if yt_description_stage not in video.stages:
                    video.stages.append(yt_description_stage)
            db.session.commit()

    def add_tags(video_uuid, tags):
        video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
        yt_tags_stage = db.session.query(YoutubeVideoStage).filter_by(stage='yt_video_tags').scalar()
        if tags != '':
            try:
                existing_yt_tags = [a for a in video.components if a.component_type == 'yt_tags'][0]
                if len(existing_yt_tags.revisions) > 0:
                    new_revision_no = f"{(max([float(a.version) for a in existing_yt_tags.revisions]) + .1):.1f}"
                else:
                    new_revision_no = 1.1

                existing_uuid = [a.uuid for a in db.session.query(YoutubeVideoComponentRevision)]
                uuid = create_uuid(existing_uuid, 9)
                entry = YoutubeVideoComponentRevision(
                    uuid=uuid,
                    version=str(new_revision_no),
                    date_time=date_time_now,
                    text=tags,
                    youtube_video_component_id=existing_yt_tags.id,
                    member_id=current_user.id,
                )
                db.session.add(entry)
                if yt_tags_stage not in video.stages:
                    video.stages.append(yt_tags_stage)

            except Exception as e:
                p(e)
                existing_uuid_list = [a.uuid for a in db.session.query(YoutubeVideoComponent)]
                uuid = create_uuid(existing_uuid_list, 9)
                entry = YoutubeVideoComponent(
                    uuid=uuid,
                    component_type='yt_tags',
                    text=tags,
                    approval_status='pending',
                    date_time=date_time_now,
                    youtube_video_id=video.id,
                    member_id=current_user.id,
                )
                db.session.add(entry)
                if yt_tags_stage not in video.stages:
                    video.stages.append(yt_tags_stage)
            db.session.commit()
    
    # -------------------------------------------------------------------------------------------------------
    if request.method == 'POST' and request.get_json:
        data = request.get_json()
        if data['type'] == 'get-existing-title':
            last_revision_yt_title = ''
            video_uuid = data['video_uuid']
            video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
            existing_yt_title_row_list = [a for a in video.components if a.component_type == 'yt_title']
            if len(existing_yt_title_row_list) > 0:
                existing_yt_title_row = existing_yt_title_row_list[0]
                if len(existing_yt_title_row.revisions) > 0:
                    last_version_no = max([float(a.version) for a in existing_yt_title_row.revisions])
                    last_revision_yt_title = [a.text for a in existing_yt_title_row.revisions if a.version == str(last_version_no)][0]
                else:
                    last_revision_yt_title = existing_yt_title_row.text
            else:
                last_revision_yt_title = ''
            return jsonify(last_revision_yt_title)
        
        if data['type'] == 'get-existing-description':
            last_revision_yt_description = ''
            video_uuid = data['video_uuid']
            video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
            existing_yt_description_row_list = [a for a in video.components if a.component_type == 'yt_description']
            if len(existing_yt_description_row_list) > 0:
                existing_yt_description_row = existing_yt_description_row_list[0]
                if len(existing_yt_description_row.revisions) > 0:
                    last_version_no = max([float(a.version) for a in existing_yt_description_row.revisions])
                    last_revision_yt_description = [a.text for a in existing_yt_description_row.revisions if a.version == str(last_version_no)][0]
                else:
                    last_revision_yt_description = existing_yt_description_row.text
            else:
                last_revision_yt_description = ''
            return jsonify(last_revision_yt_description)
        
        if data['type'] == 'get-existing-tags':
            last_revision_yt_tags = ''
            video_uuid = data['video_uuid']
            video = db.session.query(YoutubeVideo).filter_by(uuid=video_uuid).scalar()
            existing_yt_tags_row_list = [a for a in video.components if a.component_type == 'yt_tags']
            if len(existing_yt_tags_row_list) > 0:
                existing_yt_tags_row = existing_yt_tags_row_list[0]
                if len(existing_yt_tags_row.revisions) > 0:
                    last_version_no = max([float(a.version) for a in existing_yt_tags_row.revisions])
                    last_revision_yt_tags = [a.text for a in existing_yt_tags_row.revisions if a.version == str(last_version_no)][0]
                else:
                    last_revision_yt_tags = existing_yt_tags_row.text
            else:
                last_revision_yt_tags = ''
            return jsonify(last_revision_yt_tags)

        # ---------------------------------------------------------------------------------------------
        
        if data['type'] == 'add-title':
            video_uuid = data['video_uuid']
            title = data['title']
            add_title(video_uuid, title)
            return jsonify('success')
        
        if data['type'] == 'add-description':
            video_uuid = data['video_uuid']
            description = data['description']
            add_description(video_uuid, description)
            return jsonify('success')
        
        if data['type'] == 'add-tags':
            video_uuid = data['video_uuid']
            tags = data['tags']
            add_tags(video_uuid, tags)
            return jsonify('success')

        if data['type'] == 'save_seo_tasks':
            video_uuid = data['uuid']
            yt_title = data['yt_title']
            yt_description = data['yt_description']
            yt_tags = data['yt_tags']
            add_title(video_uuid, yt_title)
            add_description(video_uuid, yt_description)
            add_tags(video_uuid, yt_tags)
            return jsonify('success')


@youtube.route('/image-feedback', methods=['GET', 'POST'])
def image_feedback():
    admin = db.session.query(Role).filter_by(name='admin').one_or_none()
    youtube_img_creator = db.session.query(Role).filter_by(name='youtube_img_creator').one_or_none()
    youtube_admin = db.session.query(Role).filter_by(name='youtube_admin').one_or_none()
    if not current_user.is_authenticated:
        return redirect(url_for('account.login'))
    else:
        if youtube_img_creator in current_user.role or youtube_admin in current_user.role:
            video_uuid = request.args.get('video_uuid')
            video = YoutubeVideo.query.filter_by(uuid=video_uuid).first()
            creatives_dict = video.to_dict()
            all_mates = [(a.uuid, a.name) for a in db.session.query(Member).all() if len([b for b in a.role if b.name == 'youtube_img_creator']) > 0]
        else:
            return render_template('admin_area.html')
        return render_template('image_feedback.html', logged_in=current_user.is_authenticated, admin=admin, youtube_admin=youtube_admin, 
                               youtube_img_creator=youtube_img_creator, mates=all_mates, creatives_dict=creatives_dict)

@youtube.route('/save-revision-img', methods=['POST'])
def save_revision_img():
    if request.method == 'POST' and request.form.get('type') == 'upload_revision_img':
        revised_image = request.files.getlist('revised_images[]')[0]
        revision_image_text = request.form.get('revision_image_text')
        parent_img_uuid = request.form.get('parent_img_uuid')
        parent_image = db.session.query(YoutubeVideoCreative).filter_by(uuid=parent_img_uuid).scalar()

        base_path = f"./static/files/youtube/{parent_image.shot.scene.video.youtube_channel.id}/{parent_image.shot.scene.video.id}/image_revisions/"
        os.makedirs(base_path, exist_ok=True)

        existing_uuid_list = [a.uuid for a in db.session.query(YoutubeVideoCreativeRevision)]
        uuid = create_uuid(existing_uuid_list, 9)
        file_name = revised_image.filename
        save_path = base_path + file_name
        revised_image.save(save_path)

        version_list = [a.version for a in parent_image.revisions]
        if len(version_list) == 0:
            version = str(1.0+.1)
        else:
            version_list_int = [float(i) for i in version_list]
            version = f"{(max(version_list_int)+.1):.1f}"

        entry = YoutubeVideoCreativeRevision(
            uuid=uuid,
            version=version,
            file_path=save_path[1:],
            text=revision_image_text,
            date_time=date_time_now,
            youtube_video_creative_id=parent_image.id,
            member_id = current_user.id
        )
        db.session.add(entry)
        parent_image.approval_status = 'pending'
        temp_assigned_uuid = parent_image.assigned_to_uuid
        parent_image.assigned_to_uuid = None
        parent_image.last_assigned = temp_assigned_uuid
        db.session.commit()

        return jsonify(success='success')


@youtube.route('/save-revision', methods=['POST'])
def save_revision():
    if request.method == 'POST' and request.form.get('type') == 'upload_revision':
        scene_shot = request.form.get('scene_shot')
        creative_uuid = request.form.get('creative_uuid')
        creative_obj = db.session.query(YoutubeVideoCreative).filter_by(uuid=creative_uuid).first()
        video_id = creative_obj.shot.scene.video.id
        channel_id = creative_obj.shot.scene.video.youtube_channel.id
        existing_uuid_list = [a.uuid for a in db.session.query(YoutubeVideoCreativeRevision)]
        uuid = create_uuid(existing_uuid_list, 9)
        file = request.files['file']
        filename_base, extension = os.path.splitext(file.filename)
        revision_text = request.form.get('revision_text')
        file_name = f"{scene_shot}_{uuid}{extension}"
        media_type = file.content_type.split('/')[0]

        save_base_path = f"./static/files/youtube/{channel_id}/{video_id}/revisions/"
        os.makedirs(save_base_path, exist_ok=True)
        save_path = save_base_path + file_name
        file.save(save_path)

        if len(creative_obj.revisions) == 0:
            version = str(round(1.0+.1, 1))
        else:
            version = str(round(max([float(a.version) for a in creative_obj.revisions]) + .1, 1))

        entry = YoutubeVideoCreativeRevision(
            uuid=uuid,
            version=version,
            file_path=save_path[1:],
            text=revision_text,
            media_type=media_type,
            date_time=date_time_now,
            youtube_video_creative_id=creative_obj.id,
            member_id=current_user.id,
            status='pending'
        )
        db.session.add(entry)
        creative_obj.status = 'pending'
        temp_assigned_uuid = creative_obj.assigned_to_uuid
        creative_obj.assigned_to_uuid = None
        creative_obj.last_assigned = temp_assigned_uuid
        db.session.commit()

        return jsonify(success='success')

    if request.method == 'POST' and request.is_json:
        data = request.get_json()
        creative_uuid = data['creative_uuid']
        creative_obj = db.session.query(YoutubeVideoCreative).filter_by(uuid=creative_uuid).first()
        shot = creative_obj.shot
        scene = shot.scene
        scene_shot = f"{scene.scene}-{shot.shot}"
        main_media_type = creative_obj.media_type
        main_media_path = creative_obj.media_path
        creative_revisions = []
        for r in creative_obj.revisions:
            creative_revisions.append({
                'uuid': r.uuid,
                'version': r.version,
                'media_type': r.media_type,
                'media_path': r.file_path
            })
        camera_direction = shot.frame_direction
        direction = shot.creative_direction
        dialogue_narration = shot.dialogue_narration
        feedback_audio_path = ''

        all_version_list = [float(r.version) for r in creative_obj.revisions]
        if len(all_version_list) > 0:
            all_version_list_descending = sorted(all_version_list, reverse=True)
            for i in all_version_list_descending:
                if db.session.query(YoutubeVideoCreativeRevision).filter_by(youtube_video_creative_id=creative_obj.id, version=str(i)).scalar().feedback:
                    feedback_audio_path = db.session.query(YoutubeVideoCreativeRevision).filter_by(youtube_video_creative_id=creative_obj.id, version=str(i)).scalar().feedback
                    break
            if feedback_audio_path == '':
                feedback_audio_path = creative_obj.feedback
        else:
            feedback_audio_path = creative_obj.feedback
        
        return jsonify(success='success', scene_shot=scene_shot, main_media_type=main_media_type, main_media_path=main_media_path, creative_revisions=creative_revisions, camera_direction=camera_direction, direction=direction, dialogue_narration=dialogue_narration, feedback_audio_path=feedback_audio_path)


@youtube.route('/assign-mate', methods=['POST'])
def assign_mate():
    if request.method == 'POST' and request.form.get('type') == 'assign_mate_creative':
        creative_uuid = request.form.get('creative_uuid')
        mate_uuid = request.form.get('mate_uuid')
        creative = db.session.query(YoutubeVideoCreative).filter_by(uuid=creative_uuid).scalar()

        if mate_uuid == 'remove-mate':
            creative.assigned_to_uuid = None
            creative.status = 'pending'
            for r in creative.revisions:
                r.status = 'pending'
            db.session.commit()
            return jsonify(success='success')
        else:
            creative.assigned_to_uuid = mate_uuid
            creative.status = 'revision-required'
            db.session.commit()
            return jsonify(success='success')
        
    if request.method == 'POST' and request.form.get('type') == 'assign_creative_mate_feedback_popup':
        creative_uuid = request.form.get('creative_uuid')
        mate_uuid = request.form.get('mate_uuid')
        creative = db.session.query(YoutubeVideoCreative).filter_by(uuid=creative_uuid).scalar()
        

        if mate_uuid == 'remove-mate':
            creative.assigned_to_uuid = None
            creative.status = 'pending'
            for r in creative.revisions:
                r.status = 'pending'
            db.session.commit()
            return jsonify(success='success', creative_uuid=creative_uuid, status='pending')
        else:
            creative.assigned_to_uuid = mate_uuid
            creative.status = 'revision-required'
            db.session.commit()
            return jsonify(success='success', creative_uuid=creative_uuid, status='revision-required')

    if request.method == 'POST' and request.form.get('type') == 'assign_revision_mate_feedback_popup':
        revision_uuid = request.form.get('revision_uuid')
        mate_uuid = request.form.get('mate_uuid')
        revision_obj = db.session.query(YoutubeVideoCreativeRevision).filter_by(uuid=revision_uuid).scalar()
        cretive_obj = revision_obj.youtube_video_creative

        if mate_uuid == 'remove-mate':
            cretive_obj.assigned_to_uuid = None
            cretive_obj.status = 'pending'
            revision_obj.status = 'pending'
            db.session.commit()
            return jsonify(success='success', revision_uuid=revision_uuid, status='pending')
        else:
            cretive_obj.assigned_to_uuid = mate_uuid
            revision_obj.status = 'revision-required'
            cretive_obj.status = 'revision-required'
            db.session.commit()
            return jsonify(success='success', revision_uuid=revision_uuid, status='revision-required')

        
@youtube.route('/submit-status', methods=['POST'])
def submit_status():
    if request.method == 'POST' and request.form.get('type') == 'submit_creative_approval_status':
        creative_uuid = request.form.get('creative_uuid')
        approval_status = request.form.get('approval_status')
        creative = db.session.query(YoutubeVideoCreative).filter_by(uuid=creative_uuid).scalar()
        creative.status = approval_status
        db.session.commit()
        return jsonify(success='success')
    if request.method== 'POST' and request.form.get('type') == 'update_creative_status_feedback_popup':
        creative_uuid = request.form.get('creative_uuid')
        approval_status = request.form.get('approval_status')
        creative = db.session.query(YoutubeVideoCreative).filter_by(uuid=creative_uuid).scalar()
        creative.status = approval_status
        db.session.commit()
        return jsonify(success='success')

    if request.method == 'POST' and request.form.get('type') == 'update_revision_status_feedback_popup':
        revision_uuid = request.form.get('revision_uuid')
        approval_status = request.form.get('approval_status')
        revision_obj = db.session.query(YoutubeVideoCreativeRevision).filter_by(uuid=revision_uuid).scalar()
        creative_obj = revision_obj.youtube_video_creative
        if approval_status == 'pending' or approval_status == 'rejected':
            all_approved_revisions_count = len([a for a in creative_obj.revisions if a.status == 'approved'])
            if all_approved_revisions_count < 2:
                creative_obj.status = approval_status
        else:
            creative_obj.status = approval_status
        revision_obj.status = approval_status
        db.session.commit()
        return jsonify(success='success')
    
    
@youtube.route('/save_audio', methods=['POST'])
def save_audio():
    if request.method == 'POST' and request.form.get('type') == 'save_creative_audio':
        
        creative_uuid = request.form.get('creative_uuid')
        creative_obj = db.session.query(YoutubeVideoCreative).filter_by(uuid=creative_uuid).first()
        last_revision_obj = None
        audio = request.files['audio']
        video = creative_obj.shot.scene.video
        video_id = video.id
        channel_id = video.youtube_channel.id
        scene_shot = request.form.get('scene_shot')

        save_base_path = f"./static/files/youtube/{channel_id}/{video_id}/feedback/"
        os.makedirs(save_base_path, exist_ok=True)
        file_name = f"{scene_shot}_{creative_uuid}.webm"
        save_path = os.path.join(save_base_path, file_name)
        audio.save(save_path)

        creative_obj.feedback = save_path[1:]
        db.session.commit()

        return jsonify('success')
    
    if request.method == 'POST' and request.form.get('type') == 'save_revision_audio':
        revision_uuid = request.form.get('revision_uuid')
        revision_obj = db.session.query(YoutubeVideoCreativeRevision).filter_by(uuid=revision_uuid).first()
        audio = request.files['audio']
        video = revision_obj.youtube_video_creative.shot.scene.video
        video_id = video.id
        channel_id = video.youtube_channel.id
        scene_shot = request.form.get('scene_shot')

        save_base_path = f"./static/files/youtube/{channel_id}/{video_id}/feedback/"
        os.makedirs(save_base_path, exist_ok=True)
        file_name = f"{scene_shot}_{revision_uuid}.webm"
        save_path = os.path.join(save_base_path, file_name)
        audio.save(save_path)

        revision_obj.feedback = save_path[1:]
        db.session.commit()

        return jsonify('success')
        


@youtube.route('/project-stage-operations', methods=['GET', 'POST'])
def project_stage_operations():
    if request.method == 'POST' and request.is_json:
        data = request.get_json()
        if data['type'] == 'show_project_by_stage':
            selected_stage = data['stage']
            all_videos = db.session.query(YoutubeVideo).all()
            selected_video_uuid_name_tuple_list = []
            if selected_stage == 'all-active':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    if 'archived' not in video_stage_list and 'published' not in video_stage_list:
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))
            if selected_stage == 'pre-production':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    exclusions = ['released', 'scheduled', 'video', 'yt_tags', 'yt_description', 'yt_title', 'yt_card', 'thumbnail']
                    if all(x not in video_stage_list for x in exclusions):
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))

            elif selected_stage == 'video-done':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    if 'video' in video_stage_list and 'archived' not in video_stage_list:
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))

            elif selected_stage == 'seo-done':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    if 'yt_video_tags' in video_stage_list and 'yt_description' in video_stage_list and 'yt_title' in video_stage_list:
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))

            elif selected_stage == 'scheduled':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    if 'scheduled' in video_stage_list:
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))

            elif selected_stage == 'ready-for-publish':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    required_stages = ['video', 'yt_tags', 'yt_description', 'yt_title', 'yt_card', 'thumbnail']
                    if set(required_stages).issubset(set(video_stage_list)):
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))
            elif selected_stage == 'published':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    if 'released' in video_stage_list:
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))

            elif selected_stage == 'archived':
                for v in all_videos:
                    video_stage_list = [a.stage for a in v.stages]
                    if 'archived' in video_stage_list:
                        selected_video_uuid_name_tuple_list.append((v.uuid, v.temp_title))
            return jsonify(selected_video_uuid_name_tuple_list)


@youtube.route('/display-ready-videos', methods=['GET', 'POST'])
def display_ready_videos():
    admin = db.session.query(Role).filter_by(name='admin').scalar()

    back_video_uuid = request.args.get('video_uuid')
    published = db.session.query(YoutubeVideoStage).filter_by(stage='published').scalar()
    all_video_ready_projects_shorts = [(a.uuid, a.temp_title, [c.text for c in a.components if c.component_type == 'video_id'][0]) for a in db.session.query(YoutubeVideo).all() if len([b for b in a.components if b.component_type == 'video_id']) > 0 and 'short' in a.category and published not in a.stages]
    all_video_ready_projects_longs = [(a.uuid, a.temp_title, [c.text for c in a.components if c.component_type == 'video_id'][0]) for a in db.session.query(YoutubeVideo).all() if len([b for b in a.components if b.component_type == 'video_id']) > 0 and 'long' in a.category and published not in a.stages]
    shorts_count = len(all_video_ready_projects_shorts)
    longs_count = len(all_video_ready_projects_longs)
    return render_template('display_ready_videos.html', all_video_ready_projects_shorts=all_video_ready_projects_shorts, all_video_ready_projects_longs=all_video_ready_projects_longs, back_video_uuid=back_video_uuid,
                           shorts_count=shorts_count, longs_count=longs_count, admin=admin, logged_in=current_user.is_authenticated, current_year=current_year)