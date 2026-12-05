import os
from pprint import pprint
import random
from flask import Blueprint, render_template, request, redirect, flash, send_file, session, url_for, jsonify
from flask_login import current_user
from werkzeug.utils import secure_filename
from extensions import db, current_year,p
from pathlib import Path
from models.query import Query
from models.tool import Tools
from models.member import *
from models.videos import Demo
from models.quiz import Quiz
from models.workshop_details import *
from operations.messenger import *
from operations.miscellaneous import *
import webbrowser
from datetime import datetime, date, timedelta
import json

time_now = datetime.now()

school = Blueprint('school', __name__, static_folder='static', template_folder='templates/school')


@school.route('/', methods=['GET', 'POST'])
def home():
   admin = db.session.query(Role).filter_by(name='admin').one_or_none()
   active_course_data_list = [(a.uuid, a.topic, a.reg_close, a.brief, a.cta_photo_path_desktop, a.cta_photo_path_mobile, a.registration_status) for a in db.session.query(Workshop).all() if a.registration_status != 'closed']
   return render_template('school.html', logged_in=current_user.is_authenticated, admin=admin, active_course_data_list=active_course_data_list)


@school.route('/course_registration_template', methods=['GET', 'POST'])
def course_registration_template():
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
            if data['type'] == 'get-interested-form-user-details':
                name = current_user.name
                email = current_user.email
                phone = current_user.phone
                whatsapp = current_user.whatsapp
                return jsonify({'status': 'success', 'name': name, 'email': email, 'phone': phone, 'whatsapp': whatsapp})
            
            if data['type'] == 'save-interested-form':
                name = data['name']
                email = data['email']
                phone = data['phone']
                whatsapp = data['whatsapp']
                message = data['message']
                course_uuid = data['course_uuid']
                course_id = db.session.query(Workshop).filter_by(uuid=int(course_uuid)).scalar().id
                if current_user.is_authenticated:
                    member_id = current_user.id
                else:
                    member_id = None
                date_time_now = datetime.now().replace(microsecond=0)
                existing_uuid_list = [a.uuid for a in db.session.query(Interested).all()]
                new_uuid = create_uuid(existing_uuid_list, 9)
                entry = Interested(uuid=new_uuid,
                                   name=name, 
                                   email=email, 
                                   phone=phone, 
                                   whatsapp=whatsapp, 
                                   message=message, 
                                   member_id=member_id,
                                   course_id=course_id,
                                   date_time=str(date_time_now)
                                   )

                db.session.add(entry)
                db.session.commit()

                return jsonify(status='success!', message="Submitted successfully! We'll keep you in touch!")
    course_uuid = request.args.get('course_uuid')
    session['course_uuid'] = course_uuid

    course_obj = db.session.query(Workshop).filter_by(uuid=course_uuid).first()
    course_data_dict = course_obj.to_dict()


    return render_template('course_registration_template.html', course_data=course_data_dict, logged_in=current_user.is_authenticated)

@school.route('/workshops', methods=['GET', 'POST'])
def workshops():
    session['url'] = url_for('school.home')
    admin = db.session.query(Role).filter_by(name='admin').first()
    upcoming_workshop_list = []
    all_interested_emails = []

    current_workshop_name = db.session.query(Tools).filter_by(keyword='current_workshop').scalar().data
    current_workshop = db.session.query(Workshop).filter_by(name=current_workshop_name).scalar()
    current_workshop_details = current_workshop.details

    category = current_workshop_details.category
    sessions = current_workshop_details.sessions
    topic = current_workshop.topic
    brief = current_workshop_details.brief
    sub1 = current_workshop_details.subtopic1
    sub2 = current_workshop_details.subtopic2
    sub3 = current_workshop_details.subtopic3
    sub4 = current_workshop_details.subtopic4
    sub5 = current_workshop_details.subtopic5
    sub6 = current_workshop_details.subtopic6
    sub7 = current_workshop_details.subtopic7
    sub8 = current_workshop_details.subtopic8
    sub9 = current_workshop_details.subtopic9
    sub_list = [sub1, sub2, sub3, sub4, sub5, sub6, sub7, sub8, sub9]
    description = current_workshop_details.description
    rq1 = current_workshop_details.req1
    rq2 = current_workshop_details.req2
    rq3 = current_workshop_details.req3
    rq4 = current_workshop_details.req4
    rq5 = current_workshop_details.req5
    rq6 = current_workshop_details.req6
    rq7 = current_workshop_details.req7
    rq8 = current_workshop_details.req8
    rq9 = current_workshop_details.req9
    req_list = [rq1, rq2, rq3, rq4, rq5, rq6, rq7, rq8, rq9]
    r1 = current_workshop_details.result1
    r2 = current_workshop_details.result2
    r3 = current_workshop_details.result3
    r4 = current_workshop_details.result4
    r5 = current_workshop_details.result5
    r6 = current_workshop_details.result6
    r7 = current_workshop_details.result7
    r8 = current_workshop_details.result8
    r9 = current_workshop_details.result9
    result_list = [r1, r2, r3, r4, r5, r6, r7, r8, r9]
    date = current_workshop.date
    time = current_workshop.time
    s2_date = current_workshop.s2_date
    s3_date = current_workshop.s3_date
    s4_date = current_workshop.s4_date
    s2_time = current_workshop.s2_time
    s3_time = current_workshop.s3_time
    s4_time = current_workshop.s4_time
    if request.method == 'POST':
        if request.form.get('interested-form-hidden-workshop'):
            ws_name = request.form.get('interested-form-hidden-workshop')
            try:
                name = current_user.name
                email = current_user.email
                phone = current_user.phone
                whatsapp = current_user.whatsapp
            except Exception as e:
                print(e)
                name = request.form.get('name')
                email = request.form.get('email')
                phone = request.form.get('phone')
                whatsapp = request.form.get('whatsapp')
            message = request.form.get('message')
            all_interested = db.session.query(Query).filter_by(interested_ws=ws_name)

            for i in all_interested:
                all_interested_emails.clear()
                all_interested_emails.append(i.email)

            if email not in all_interested_emails:
                entry = Query(
                    name=name,
                    email=email,
                    phone=phone,
                    whatsapp=whatsapp,
                    interested_ws=ws_name,
                    message=message
                )
                db.session.add(entry)
                db.session.commit()
                flash("Successfully saved details. We'll notify you when time comes!", "success")
            else:
                print('email found!')

        if request.form.get('know-more') == 'know-more':
            ws = request.form.get('submit')
            main_ws_on_page = db.session.query(Workshop).filter_by(name=ws).first()
            workshop = db.session.query(Workshop).filter_by(name=ws).first()
            workshop_details = workshop.details

            category = workshop_details.category
            sessions = workshop_details.sessions
            topic = workshop.topic
            brief = workshop_details.brief
            sub1 = workshop_details.subtopic1
            sub2 = workshop_details.subtopic2
            sub3 = workshop_details.subtopic3
            sub4 = workshop_details.subtopic4
            sub5 = workshop_details.subtopic5
            sub6 = workshop_details.subtopic6
            sub7 = workshop_details.subtopic7
            sub8 = workshop_details.subtopic8
            sub9 = workshop_details.subtopic9
            sub_list = [sub1, sub2, sub3, sub4, sub5, sub6, sub7, sub8, sub9]
            description = workshop_details.description
            rq1 = workshop_details.req1
            rq2 = workshop_details.req2
            rq3 = workshop_details.req3
            rq4 = workshop_details.req4
            rq5 = workshop_details.req5
            rq6 = workshop_details.req6
            rq7 = workshop_details.req7
            rq8 = workshop_details.req8
            rq9 = workshop_details.req9
            req_list = [rq1, rq2, rq3, rq4, rq5, rq6, rq7, rq8, rq9]
            r1 = workshop_details.result1
            r2 = workshop_details.result2
            r3 = workshop_details.result3
            r4 = workshop_details.result4
            r5 = workshop_details.result5
            r6 = workshop_details.result6
            r7 = workshop_details.result7
            r8 = workshop_details.result8
            r9 = workshop_details.result9
            result_list = [r1, r2, r3, r4, r5, r6, r7, r8, r9]
            date = workshop.date
            time = workshop.time
            s2_date = workshop.s2_date
            s3_date = workshop.s3_date
            s4_date = workshop.s4_date
            s2_time = workshop.s2_time
            s3_time = workshop.s3_time
            s4_time = workshop.s4_time

            workshops = db.session.query(Workshop)
            for workshop in workshops:
                if not workshop.reg_start and not workshop.reg_close and workshop.name != ws:
                    upcoming_workshop_list.append(workshop.name)
            upcoming_workshop_list.append(main_ws_on_page.name)
            cover_path = f"../static/images/workshops/{ws}/cover.jpg"

            # ------------------------------------------ INSTRUCTOR ARTWORKS ----------------------------------------- #
            artworks = []
            try:
                member_id = 1
                teacher = db.session.query(Member).filter_by(id=member_id).one_or_none()
                first_name = teacher.name.split(' ')[0]
                artworks_dir = f'static/files/users/{first_name}{member_id}/artworks/thumbnail/'
                for entry in os.scandir(artworks_dir):
                    if entry.is_file():
                        artworks.append(f'/{artworks_dir}{entry.name}')
                random.shuffle(artworks)
            except Exception as e:
                print(e)

            return render_template('workshops_second.html', category=category, topic=topic, sessions=sessions,
                                   brief=brief,
                                   sub_list=sub_list, description=description, req_list=req_list,
                                   result_list=result_list,
                                   logged_in=current_user.is_authenticated,
                                   upcoming_workshop_list=upcoming_workshop_list, date=date, cover_path=cover_path,
                                   time=time, admin=admin, ws=ws, s2_date=s2_date, s3_date=s3_date, s4_date=s4_date,
                                   s2_time=s2_time, s3_time=s3_time, s4_time=s4_time, artworks=artworks)

    workshops = db.session.query(Workshop)
    reg_status = db.session.query(Tools).filter_by(keyword='reg_status').one().data
    for workshop in workshops:
        if not workshop.reg_start:
            upcoming_workshop_list.append(workshop.name)
    cover_path = f"../static/images/workshops/{current_workshop_name}/cover.jpg"

    # ------------------------------------------------ INSTRUCTOR ARTWORKS ----------------------------------------- #
    artworks = []

    try:
        member_id = 1
        teacher = db.session.query(Member).filter_by(id=member_id).one_or_none()
        first_name = teacher.name.split(' ')[0]
        artworks_dir = f'static/files/users/{first_name}{member_id}/artworks/thumbnail/'
        for entry in os.scandir(artworks_dir):
            if entry.is_file():
                artworks.append(f'/{artworks_dir}{entry.name}')
        random.shuffle(artworks)
    except Exception as e:
        print(e)

    return render_template('workshops_main.html', category=category, topic=topic, sessions=sessions, brief=brief,
                           sub_list=sub_list, description=description, req_list=req_list, result_list=result_list,
                           logged_in=current_user.is_authenticated, upcoming_workshop_list=upcoming_workshop_list,
                           date=date, time=time, admin=admin, reg_status=reg_status, cover_path=cover_path,
                           current_workshop_name=current_workshop_name, s2_date=s2_date, s3_date=s3_date,
                           s4_date=s4_date, s2_time=s2_time, s3_time=s3_time, s4_time=s4_time, artworks=artworks)


@school.route('/upcoming_workshop', methods=['GET', 'POST'])
def upcoming_workshop():
    session['url'] = url_for('school.upcoming_workshop')
    upcoming_workshop_list = []
    admin = db.session.query(Role).filter_by(name='admin').first()
    # ---------------------------------------------- INSTRUCTOR ARTWORKS ----------------------------------------- #

    member_id = 1
    teacher = db.session.query(Member).filter_by(id=member_id).one_or_none()
    first_name = teacher.name.split(' ')[0]
    artworks = []
    artworks_dir = f'static/files/users/{first_name}{member_id}/artworks/thumbnail/'
    for entry in os.scandir(artworks_dir):
        if entry.is_file():
            artworks.append(f'/{artworks_dir}{entry.name}')
    random.shuffle(artworks)

    if request.form.get('submit'):
        ws = request.form.get('submit')
        main_ws_on_page = db.session.query(Workshop).filter_by(name=ws).first()
        workshop = db.session.query(Workshop).filter_by(name=ws).first()
        workshop_details = workshop.details

        category = workshop_details.category
        sessions = workshop_details.sessions
        topic = workshop.topic
        brief = workshop_details.brief
        sub1 = workshop_details.subtopic1
        sub2 = workshop_details.subtopic2
        sub3 = workshop_details.subtopic3
        sub4 = workshop_details.subtopic4
        sub5 = workshop_details.subtopic5
        sub6 = workshop_details.subtopic6
        sub7 = workshop_details.subtopic7
        sub8 = workshop_details.subtopic8
        sub9 = workshop_details.subtopic9
        sub_list = [sub1, sub2, sub3, sub4, sub5, sub6, sub7, sub8, sub9]
        description = workshop_details.description
        rq1 = workshop_details.req1
        rq2 = workshop_details.req2
        rq3 = workshop_details.req3
        rq4 = workshop_details.req4
        rq5 = workshop_details.req5
        rq6 = workshop_details.req6
        rq7 = workshop_details.req7
        rq8 = workshop_details.req8
        rq9 = workshop_details.req9
        req_list = [rq1, rq2, rq3, rq4, rq5, rq6, rq7, rq8, rq9]
        r1 = workshop_details.result1
        r2 = workshop_details.result2
        r3 = workshop_details.result3
        r4 = workshop_details.result4
        r5 = workshop_details.result5
        r6 = workshop_details.result6
        r7 = workshop_details.result7
        r8 = workshop_details.result8
        r9 = workshop_details.result9
        result_list = [r1, r2, r3, r4, r5, r6, r7, r8, r9]
        date = workshop.date
        time = workshop.time
        s2_date = workshop.s2_date
        s3_date = workshop.s3_date
        s4_date = workshop.s4_date
        s2_time = workshop.s2_time
        s3_time = workshop.s3_time
        s4_time = workshop.s4_time

        workshops = db.session.query(Workshop)
        for workshop in workshops:
            if not workshop.reg_start and not workshop.reg_close and workshop.name != ws:
                upcoming_workshop_list.append(workshop.name)
        upcoming_workshop_list.append(main_ws_on_page.name)
        cover_path = f"../static/images/workshops/{ws}/cover.jpg"

        return render_template('workshops_second.html', category=category, topic=topic, sessions=sessions,
                               brief=brief,
                               sub_list=sub_list, description=description, req_list=req_list,
                               result_list=result_list,
                               logged_in=current_user.is_authenticated,
                               upcoming_workshop_list=upcoming_workshop_list, date=date, cover_path=cover_path,
                               time=time, admin=admin, ws=ws, s2_date=s2_date, s3_date=s3_date, s4_date=s4_date,
                               s2_time=s2_time, s3_time=s3_time, s4_time=s4_time, artworks=artworks)
    if request.args:
        ws = request.args.get('workshop')
        main_ws_on_page = db.session.query(Workshop).filter_by(name=ws).first()
        workshop = db.session.query(Workshop).filter_by(name=ws).first()
        workshop_details = workshop.details

        category = workshop_details.category
        sessions = workshop_details.sessions
        topic = workshop.topic
        brief = workshop_details.brief
        sub1 = workshop_details.subtopic1
        sub2 = workshop_details.subtopic2
        sub3 = workshop_details.subtopic3
        sub4 = workshop_details.subtopic4
        sub5 = workshop_details.subtopic5
        sub6 = workshop_details.subtopic6
        sub7 = workshop_details.subtopic7
        sub8 = workshop_details.subtopic8
        sub9 = workshop_details.subtopic9
        sub_list = [sub1, sub2, sub3, sub4, sub5, sub6, sub7, sub8, sub9]
        description = workshop_details.description
        rq1 = workshop_details.req1
        rq2 = workshop_details.req2
        rq3 = workshop_details.req3
        rq4 = workshop_details.req4
        rq5 = workshop_details.req5
        rq6 = workshop_details.req6
        rq7 = workshop_details.req7
        rq8 = workshop_details.req8
        rq9 = workshop_details.req9
        req_list = [rq1, rq2, rq3, rq4, rq5, rq6, rq7, rq8, rq9]
        r1 = workshop_details.result1
        r2 = workshop_details.result2
        r3 = workshop_details.result3
        r4 = workshop_details.result4
        r5 = workshop_details.result5
        r6 = workshop_details.result6
        r7 = workshop_details.result7
        r8 = workshop_details.result8
        r9 = workshop_details.result9
        result_list = [r1, r2, r3, r4, r5, r6, r7, r8, r9]
        date = workshop.date
        time = workshop.time
        s2_date = workshop.s2_date
        s3_date = workshop.s3_date
        s4_date = workshop.s4_date
        s2_time = workshop.s2_time
        s3_time = workshop.s3_time
        s4_time = workshop.s4_time

        workshops = db.session.query(Workshop)
        for workshop in workshops:
            if not workshop.reg_start and not workshop.reg_close and workshop.name != ws:
                upcoming_workshop_list.append(workshop.name)
        upcoming_workshop_list.append(main_ws_on_page.name)
        cover_path = f"../static/images/workshops/{ws}/cover.jpg"

        return render_template('workshops_second.html', category=category, topic=topic, sessions=sessions,
                               brief=brief,
                               sub_list=sub_list, description=description, req_list=req_list,
                               result_list=result_list,
                               logged_in=current_user.is_authenticated,
                               upcoming_workshop_list=upcoming_workshop_list, date=date, cover_path=cover_path,
                               time=time, admin=admin, ws=ws, s2_date=s2_date, s3_date=s3_date, s4_date=s4_date,
                               s2_time=s2_time, s3_time=s3_time, s4_time=s4_time, artworks=artworks)
    upcoming_workshop_dict = {}
    workshops = db.session.query(Workshop)
    for workshop in workshops:
        if not workshop.reg_start:
            ws_name = workshop.name
            ws_topic = workshop.topic
            upcoming_workshop_dict[ws_name] = ws_topic
    return render_template('upcoming_workshops.html', upcoming_workshop_dict=upcoming_workshop_dict,
                           logged_in=current_user.is_authenticated)


@school.route('/classroom', methods=['GET', 'POST'])
def classroom():
    role = ''
    session['url'] = url_for('school.classroom')
    admin = db.session.query(Role).filter_by(name='admin').one_or_none()
    if current_user.is_authenticated:
        if admin in current_user.role:
            role = 'admin'
    all_recorded_video_urls = []
    vid_caption_list = []
    qa_recorded_video_urls = []
    qa_vid_caption_list = []

    workshops = db.session.query(Workshop).all()
    q_a_ws_list = []
    for workshop in workshops:
        try:
            if workshop.details.category == 'Q&A':
                q_a_ws_list.append(workshop)

            # if workshop.details.category == 'Q&A':
            #     print('Got the details category qa')
            #     q_a_ws_list.append(workshop)
            # else:
            #     print('skipped category verification')
            q_a_ws_list.reverse()
            all_qa = q_a_ws_list
            for i in all_qa:
                nm = i.name
                topic = i.topic
                vid_list = [i.yt_p1_id, i.yt_p2_id, i.yt_p3_id, i.yt_p4_id]
                for n in range(len(vid_list)):
                    if vid_list[n]:
                        part = f"Part-{n + 1}"
                        caption = f'{nm}-{topic} | {part}'
                        qa_recorded_video_urls.append(vid_list[n])
                        qa_vid_caption_list.append(caption)
        except Exception as e:
            p(e)

    q_a_video_count = len(qa_recorded_video_urls)
    video_count = len(all_recorded_video_urls)

    all_demo_url_list = []
    demo_caption_list = []
    part_list = []
    title_list = []

    result = db.session.query(Demo)
    for r in result:
        url1 = r.vid_id1
        url2 = r.vid_id2
        url3 = r.vid_id3

        if url1 and url1 != '':
            all_demo_url_list.append(url1)
            if url2:
                part_list.append(' | Part 1')
            demo_caption_list.append(r.caption)
            title_list.append(r.title)
        if url2 and url2 != '':
            all_demo_url_list.append(url2)
            part_list.append(' | Part 2')
            demo_caption_list.append(r.caption)
            title_list.append(r.title)
        if url3 and url3 != '':
            all_demo_url_list.append(url3)
            part_list.append(' | Part 3')
            demo_caption_list.append(r.caption)
            title_list.append(r.title)

        demo_caption_list.append(r.caption)

    demo_count = len(all_demo_url_list)
    ws_dict = {}
    

    if request.method == 'POST':
        if request.form.get('download-file'):
            file_path = request.form.get('download-file')
            file_name = request.form.get('file-name')
            ws_uuid = file_path.split('/')[-4]
            ws_topic = db.session.query(Workshop).filter_by(uuid=ws_uuid).one_or_none().topic
            file_full_name = f"{ws_topic}_notes_{file_name.split('$')[1]}"
            with open("download_log.txt", "a") as f:
                f.write(f'{file_full_name} -- downloaded by -- {current_user.name}--{current_user.email}--'
                        f'Id: {current_user.id}---Time: {time_now}\n')
            return send_file(path_or_file=file_path, as_attachment=True, download_name=file_full_name)
        if request.form.get('download-assignment'):
            file_path = request.form.get('download-assignment')
            file_name = request.form.get('file-name')
            ws_uuid = file_path.split('/')[-4]
            ws_topic = db.session.query(Workshop).filter_by(uuid=ws_uuid).one_or_none().topic
            file_full_name = f"{ws_topic}_assignment_{file_name.split('$')[1]}"
            with open("download_log.txt", "a") as f:
                f.write(f'{file_full_name} -- downloaded by -- {current_user.name}--{current_user.email}--'
                        f'Id: {current_user.id}---Time: {time_now}\n')
            return send_file(path_or_file=file_path, as_attachment=True, download_name=file_full_name)
# ---------------------------------------- Course/Workshop Thumbnails --------------------------------------------- #
    workshop_name_thumbnail_dict = {}
    ws_thumbnail_base_url = "../static/images/courses/"
    workshop_list = db.session.query(Workshop).order_by(Workshop.id).all()
    workshop_list.reverse()
    for workshop in workshop_list:
        uuid = workshop.uuid
        name = workshop.name
        try:
            category = workshop.category
            if category != 'Q&A':
                thumbnail = f'{ws_thumbnail_base_url}{uuid}/thumbnail.jpg'
                workshop_name_thumbnail_dict[name] = {'name':name,
                                                    'uuid':uuid,
                                                    'thumbnail_url':thumbnail}
        except Exception as e:
            p(e)
    workshop_count = len(workshop_name_thumbnail_dict)
    



# ------------------------------------------------------- QUIZ ---------------------------------------------------------------------- #
    result = db.session.query(Quiz).all()
    questions = {}
    category_list = []
    for r in result:
        q_id = r.id
        q = r.question
        oa = r.option_a.strip()
        ob = r.option_b.strip()
        oc = r.option_c.strip()
        od = r.option_d.strip()
        oe = r.option_e.strip()
        ans = r.answer
        cat = r.category
        subcat = r.subcategory
        level = r.level
        t_played = r.time_played
        t_correct = r.time_correct
        answer = ''
        if oa[0] == ans:
            answer = oa
        elif ob[0] == ans:
            answer = ob
        elif oc[0] == ans:
            answer = oc
        elif od[0] == ans:
            answer = od
        elif oe[0] == oe:
            answer = oe

        if cat not in category_list:
            category_list.append(cat)
        entry = {
            'q': q,
            'oa': oa,
            'ob': ob,
            'oc': oc,
            'od': od,
            'oe': oe,
            'ans': ans,
            'answer': answer,
            'cat': cat,
            'subcat': subcat,
            'level': level,
            't_played': t_played,
            't_correct': t_correct
        }
        questions[q_id] = entry
    date_today = date.today()    

    return render_template('classroom.html', vid_id_list=qa_recorded_video_urls, qa_caption_list=qa_vid_caption_list
                           , qa_video_count=q_a_video_count, yt_vid_id_list=all_recorded_video_urls,
                           vid_caption_list=vid_caption_list, workshop_count=workshop_count,
                           logged_in=current_user.is_authenticated, admin=admin, all_demo_url_list=all_demo_url_list,
                           demo_caption_list=demo_caption_list, part_list=part_list, demo_count=demo_count,
                           title_list=title_list, ws_dict=ws_dict,
                           questions=questions, category_list=category_list,role=role,
                           ws_thumbnail_dict=workshop_name_thumbnail_dict)


@school.route('/course', methods=['GET','POST'])
def course():
    admin = db.session.query(Role).filter_by(name='admin').scalar()
    session['url'] = url_for('school.course')
    if current_user.is_authenticated:               
        if 'ws_uuid' in session or request.args.get('ws_uuid'):
            if request.method == 'POST' and request.is_json:
                data = request.get_json()

                if data['category'] == 'notes':
                    notes_path = os.path.relpath(data['notes_path'])
                    return send_file(notes_path, as_attachment=True)
                
                elif data['category'] == 'assignment':
                    assignment_path = data['assignment_path']
                    return send_file(assignment_path, as_attachment=True)

                elif data['category'] == 'book':
                    book_path = data['book_path']
                    return send_file(book_path, as_attachment=True)

            vid_id_list = []
            vid_caption_list = []
            
            if request.args.get('ws_uuid'):
                ws_uuid = request.args.get('ws_uuid')
                session['ws_uuid'] = request.args.get('ws_uuid')

            else:
                ws_uuid = session.get('ws_uuid')
            
            ws_id = db.session.query(Workshop).filter_by(uuid=ws_uuid).scalar().id
            enrolment_alert = db.session.query(Tools).filter_by(keyword='show_next_month_enrolment_alert').scalar().data
            course = db.session.query(Workshop).filter_by(uuid=ws_uuid).scalar()
            course_month_list = course.months
            category = course.category
            course_topic = course.topic
            non_enrolment_msg = ""
            non_enrolment_msg_submissions = ""
            pending_count = 0
            pending = []
            course_enrolled_months = []
            all_enrolled_months = [m for m in current_user.ws_months if m.workshop_id == ws_id]

            for m in course_month_list:
                if m not in all_enrolled_months:
                    if len(m.videos) != 0:
                        pending.append(m)
                else:
                    course_enrolled_months.append(m)
            pending_count = len(pending)
            current_course_month_no = db.session.query(Tools).filter_by(keyword='current_course_month').scalar().data
        
            next_course_month_no = int(current_course_month_no) + 1
            # for m in course_month_list:
            #     if m.month == int(current_course_month_no):
            #         current_course_month = m

            for m in course_enrolled_months:
                month_no = m.month
                if month_no == next_course_month_no:
                    enrolment_alert = 'off'


            non_enrolment_msg_months = ''
            for i in range(pending_count):
                    if i < pending_count-2:
                        non_enrolment_msg_months = non_enrolment_msg_months + 'month ' + str(pending[i].month) + ', '
                    if i == pending_count-2:
                        non_enrolment_msg_months = non_enrolment_msg_months + 'month ' + str(pending[i].month) + ' and '
                    if i == pending_count-1:
                        non_enrolment_msg_months = non_enrolment_msg_months + 'month ' + str(pending[i].month)
            non_enrolment_msg = f"You have not enrolled in {non_enrolment_msg_months}. So you cannot see the contents of these months."
            non_enrolment_msg_submissions = f"You have not enrolled in {non_enrolment_msg_months}. So you cannot submit assignments any more."

    # ------------------------------------------ RECORDED VIDEO ------------------------------------------------------- #
            if category == 'course':
                vid_date_list = []
                for month in course_enrolled_months:
                    temp_vid_list = month.videos
                    for v in temp_vid_list:
                        vid_date_list.append(v.date_time)
                for date in vid_date_list:
                    vid = db.session.query(MonthVideos).filter_by(date_time=date).scalar()
                    vid_id_list.append(vid.vid_id)
                    vid_caption_list.append(vid.title)
                vid_id_list.reverse()
                vid_caption_list.reverse()

            else:
                if category != 'Q&A':
                    topic = course.topic
                    vid_list = [course.yt_p1_id, course.yt_p2_id, course.yt_p3_id, course.yt_p4_id]
                    for n in range(len(vid_list)):
                        if vid_list[n]:
                            part = f"Part-{n + 1}"
                            caption = f'{topic} | {part}'
                            vid_id_list.append(vid_list[n])
                            vid_caption_list.append(caption)
                else:
                    print(course.details.category)

            video_count = len(vid_id_list)

    # ----------------------------------- ASSESSMENT VIDEOS ---------------------------------------------------#
            assessment_vid_dict = {}
            my_assessed_vid_dict = {}

            all_assessed_videos = []

            for m in course_enrolled_months:
                videos = m.assignment_assessment_videos
                for v in videos:
                    if v.yt_vid_id:
                        all_assessed_videos.append(v)
                    
            for v in all_assessed_videos:
                assessment_vid_dict[v.vid_caption] = {
                    'vid_id': v.yt_vid_id,
                    'vid_caption': v.vid_caption
                }
            assessment_video_count = len(assessment_vid_dict)
            for v in all_assessed_videos:
                member_uuid_list = json.loads(v.member_uuid_list)
                if str(current_user.uuid) in member_uuid_list:
                    my_assessed_vid_dict[v.vid_caption] = {
                        'vid_id': v.yt_vid_id,
                        'vid_caption': v.vid_caption
                    }
            my_assessed_video_count = len(my_assessed_vid_dict)


    # -------------------------------------- DEMO VIDEOS ------------------------------------------------------ #
            demo_vid_dict = {}
            all_demo_videos = []
            for m in course_enrolled_months:
                videos = m.demos
                for v in videos:
                    all_demo_videos.append(v)
            for v in all_demo_videos:
                demo_vid_dict[v.vid_caption] = {
                    'vid_id': v.yt_vid_id,
                    'vid_caption': v.vid_caption
                }
            demo_video_count = len(demo_vid_dict)

            # ------------------------------ STUDY MATERIAL ----------------------------------------------- #
            study_material_dict = {}
            all_datetime_list = []
            for m in course_enrolled_months:
                base_dir = f"static/files/courses/{ws_uuid}/{m.month}/notes"
                all_notes = db.session.query(MonthNotes).filter_by(month_id=m.month).all()
                for a in all_notes:
                    full_file_name = a.file_name
                    file_name = a.file_name.split('$')[1]
                    all_datetime_list.append(a.date_time)
                    material = {
                        'file_name': file_name,
                        'file_path': base_dir+'/'+full_file_name
                    }
                    study_material_dict[a.date_time] = material
            study_material_dict = dict(reversed(study_material_dict.items()))
            study_material_count = len(study_material_dict) 

            # ----------------------------------- ASSIGNMENTS ---------------------------------------------- #
            assignments_dict = {}
            all_datetime_list = []
            for m in course_enrolled_months:
                base_dir = f"static/files/courses/{ws_uuid}/{m.month}/assignments"
                all_assignments = db.session.query(MonthAssignments).filter_by(month_id=m.month).all()
                for a in all_assignments:
                    full_file_name = a.file_name
                    file_name = a.file_name.split('$')[1]
                    all_datetime_list.append(a.date_time)
                    material = {
                        'file_name': file_name,
                        'file_path': base_dir+'/'+full_file_name
                    }
                    assignments_dict[a.date_time] = material
            assignments_dict = dict(reversed(assignments_dict.items()))
            assignments_count = len(assignments_dict)
# -------------------------------------------- BOOKS ------------------------------------------------------ #
            books_dict = {}

            for m in course_enrolled_months:
                base_dir = f"static/files/courses/{ws_uuid}/{m.month}/books"
                all_books = db.session.query(MonthBook).filter_by(month_id=m.month).all()
                for a in all_books:
                    full_file_name = a.file_name
                    file_name = a.file_name.split('$')[1]
                    material = {
                        'file_name': file_name,
                        'file_path': base_dir+'/'+full_file_name
                    }
                    books_dict[a.date_time] = material
            books_dict = dict(reversed(books_dict.items()))
            books_count = len(books_dict)
# ------------------------------------------ SUBMITTED ASSIGNMENTS GALLERY --------------------------------------- #
            submitted_assignments_list = []
            all_submitted_pending_assignments_dict = {}
            current_course_all_assignments_dir = f"static/files/courses/{ws_uuid}/assignment-submissions/"
            if not os.path.exists(current_course_all_assignments_dir):
                os.makedirs(current_course_all_assignments_dir)
            student_uuid = current_user.uuid
            dir_path = Path(current_course_all_assignments_dir)
            all_submitted_assignments = [str(f) for f in dir_path.iterdir() if f.is_file()]
            for a in all_submitted_assignments:
                student_name = a.split('_')[2].split(' ')[0]
                all_submitted_pending_assignments_dict["../"+a] = {'student_name': student_name}
                if a.split('_')[1] == str(student_uuid):
                    submitted_assignments_list.append('../'+a)
            my_submitted_assignment_list_count = len(submitted_assignments_list)
            all_submitted_pending_assignments_dict_count = len(all_submitted_pending_assignments_dict)
# --------------------------------------- ALL PENDING SUBMITTED ASSIGNMENTS GALLERY -------------------------------#
            
            # ------------------------------- ASSIGNMENTS SUBMISSION ------------------------------------------ #
            if request.method == 'POST':
                if request.form.get('submit') == 'submit_assignments':
                    files = request.files.getlist('assignments')
                    file_count = len(files)
                    ws_uuid = session.get('ws_uuid')
                    student_uuid = current_user.uuid
                    student_name = current_user.name

                    folder = f'./static/files/courses/{ws_uuid}/assignment-submissions/'
                    if not os.path.exists(folder):
                        os.makedirs(folder)
                    
                    for file in files:
                        if file.filename == '':
                            flash('No selected file', 'error')
                            return redirect(request.url)
                        else:
                            filename = secure_filename(file.filename)
                            file_name = f"{ws_uuid}_{student_uuid}_{student_name}_{filename}"
                            file.save(f"{folder}{file_name}")
                    date_time = datetime.now().replace(microsecond=0)
                    subject = f"ASSIGNMENT SUBMISSION - {date_time}"
                    total_assignment_count = len(os.listdir(folder)) - 1
                    body = f"{file_count} assignments submitted by {current_user.name}.\nTotal submissions: {total_assignment_count}"
                    send_email_school(subject, ['shwetabhartist@gmail.com'], body, '', '')
                    flash("Images uploaded successfully!", "success")
                    return redirect(url_for('school.course') + '#submit-assignments')
            # -------------------------------------------------------------------------------------------------- #
# ------------------------------------------- TESTIMONIALS ------------------------------------------------------ #

            testimonial_dict = {}
            all_testimonials = db.session.query(Testimonial).all()
            index = 0
            for t in all_testimonials:
                testimonial_dict[index] = {
                    'author_name': t.author_name,
                    'quote': t.quote,
                    'avatar_path': t.avatar_path,
                    'role': t.role,
                    'place': t.place
                }
                index += 1
            testimonial_count = len(testimonial_dict)
            testimonial_dict_items = list(testimonial_dict.items())
            random.shuffle(testimonial_dict_items)
            testimonial_dict = dict(testimonial_dict_items)
            # ----------------------------------- WORKSHOP FEEDBACK ---------------------------------------------- #
            ws_credit_dict = {}
            total_ws_credits = 0
            all_workshop_with_credit = []
            total_topic_credits = 0
            feedback_topics_data = db.session.query(Tools).filter_by(keyword='artwork_feedback_topics').scalar().data
            feedback_topic_list = feedback_topics_data.split('/')
            try:
                result = db.session.query(FeedbackCredits).filter_by(student_id=current_user.id, category='workshop').all()
                for r in result:
                    if r.credits > 0:
                        all_workshop_with_credit.append(r.workshop_id)
                for a in all_workshop_with_credit:
                    workshop_topic = db.session.query(Workshop).filter_by(id=a).scalar().topic
                    feedback_credit = db.session.query(FeedbackCredits).filter_by(workshop_id=a).scalar()
                    w_credits = feedback_credit.credits
                    total_ws_credits += int(w_credits)
                    credit_date = feedback_credit.date
                    date_object = datetime.strptime(credit_date, '%Y-%m-%d')
                    expiry_date_obj = date_object + timedelta(days=30)
                    expiry_date = expiry_date_obj.strftime('%Y-%m-%d')
                    entry = {
                        'title': workshop_topic,
                        'credits': w_credits,
                        'expiry': expiry_date
                    }
                    ws_credit_dict[a] = entry
            except Exception as e:
                print(e)

            no_ws_credit_dict = len(ws_credit_dict)
            total_ws_credits = ''
            try:
                total_topic_credits = db.session.query(FeedbackCredits).filter_by(student_id=current_user.id, category='topic').scalar().credits
            except Exception as e:
                print(e)
        else:
            return redirect(url_for('school.classroom'))
    else:
        return redirect(url_for('account.login', instruction='Log in to continue'))

    referral_code = current_user.referral_code
    all_available_referral_transactions = [a for a in current_user.referral_transactions if a.status == 'available']
    available_referral_amount = 0
    if len(all_available_referral_transactions) > 0:
        for t in all_available_referral_transactions:
            available_referral_amount += t.amount

    return render_template('course.html', logged_in=current_user.is_authenticated,
                           video_count=video_count, vid_id_list=vid_id_list, vid_caption_list=vid_caption_list,
                           ws_topic=course_topic, study_material_dict=study_material_dict, study_material_count=study_material_count,
                           assignments_dict=assignments_dict, assignments_count=assignments_count, no_ws_credit_dict=no_ws_credit_dict,
                           total_topic_credits=total_topic_credits, ws_uuid=ws_uuid, books_dict=books_dict, books_count=books_count,
                           ws_credit_dict=ws_credit_dict, total_ws_credits=total_ws_credits,
                           feedback_topic_list=feedback_topic_list, assessment_vid_dict=assessment_vid_dict, assessment_video_count=assessment_video_count,
                           demo_vid_dict=demo_vid_dict, demo_video_count=demo_video_count, non_enrolment_msg=non_enrolment_msg, pending_count=pending_count, enrolment_alert=enrolment_alert,
                           non_enrolment_msg_submissions=non_enrolment_msg_submissions, current_year=current_year, submitted_assignments_list=submitted_assignments_list, admin=admin,
                           all_submitted_pending_assignments_dict=all_submitted_pending_assignments_dict, my_submitted_assignment_list_count=my_submitted_assignment_list_count,
                           all_submitted_pending_assignments_dict_count=all_submitted_pending_assignments_dict_count, testimonial_dict=testimonial_dict, testimonial_count=testimonial_count,
                           my_assessed_vid_dict=my_assessed_vid_dict, my_assessed_video_count=my_assessed_video_count, referral_code=referral_code, available_referral_amount=available_referral_amount)


@school.route('/submit-feedback-files', methods=['GET', 'POST'])
def submit_feedback_files():
    # -------------------------------------------- TEACHER'S FEEDBACK ------------------------------------------------- #

    if request.method == 'POST':
        # if request.form.get('submit-topic-feedback') == 'Submit Artworks':
        #     if 'ws-feedback-files' not in request.files:
        #         flash('No file part', 'error')
        #         return redirect(request.url)
        #     files = request.files.getlist('ws-feedback-files')
        #     no_submitted_files = len(files)

        #     
        #     # ----------------------------------------------------------------------------------- #

        #     folder = f'static/files/users/{current_user.uuid}/teacher_feedback/pending/'
        #     if not os.path.exists(folder):
        #         os.makedirs(folder)

        #     for file in files:
        #         if file.filename == '':
        #             flash('No selected file', 'error')
        #             return redirect(request.url)
        #         filename_base = secure_filename(file.filename)
        #         filename =f"{feedback_uuid}$${filename_base}" 
        #         # file.save(os.path.join(folder, filename))

                

        #     # deduct total credits ----------------------------------------------------------------------
            
        #     return redirect(url_for('school.course', _anchor='ws-feedback-form'))
        
        if request.form.get('submit-topic-feedback') == 'Submit Artworks':
            all_feedback_uuid_list = []

            topic = request.form.get('topic')
            if 'topic-feedback-files' not in request.files:
                flash('No file part', 'error')
                return redirect(request.url)
            files = request.files.getlist('topic-feedback-files')
            no_files = len(files)
            folder = f'static/files/users/{current_user.uuid}/teacher-feedbacks/pending/'
            if not os.path.exists(folder):
                os.makedirs(folder)
            for file in files:
            # -------------------------------------- CREATE FEEDBACK UUID ----------------------------- #
                try:
                    all_feedbacks = db.session.query(FeedbackVideos).all()
                    for f in all_feedbacks:
                        all_feedback_uuid_list.append(f.uuid)
                except Exception as e:
                    p(e)
                
                feedback_uuid = ''
                process_continue = True
                while process_continue:
                    feedback_uuid = random.randint(10000000, 99999999)
                    if feedback_uuid not in all_feedback_uuid_list:
                        process_continue = False
            # ------------------------------------------------------------------------------------------ #
                if file.filename == '':
                    flash('No selected file', 'error')
                    return redirect(request.url)
                filename_base = secure_filename(file.filename)
                filename = f"{feedback_uuid}$${filename_base}"
                file.save(os.path.join(folder, filename))

                date_today = date.today()
                entry = FeedbackVideos(
                    yt_vid_id='',
                    date=date_today,
                    member_uuid=current_user.uuid,
                    topic=topic,
                    instructor='Shwetabh Suman',
                    uuid=feedback_uuid,
                    status='pending',
                    artwork_title=filename_base
                )
                db.session.add(entry)
                db.session.commit()
            flash('Successfully Submitted', 'success')
            p('submitted')
            return redirect(url_for('school.course', ws_uuid=session.get('ws_uuid')))
    return redirect(url_for('school.course'), ws_uuid=session.get('ws_uuid'))


@school.route('/save-quiz-data', methods=['POST'])
def save_quiz_data():
    if request.is_json:
        data = request.get_json()
        correct = data['correct']
        current_q_id = data['current_q_id']
        time_played = db.session.query(Quiz).filter_by(id=current_q_id).one_or_none().time_played
        time_correct = db.session.query(Quiz).filter_by(id=current_q_id).one_or_none().time_correct
        time_p = time_played+1
        time_c = time_correct+correct
        db.session.query(Quiz).filter_by(id=current_q_id).one_or_none().time_played = time_p
        db.session.query(Quiz).filter_by(id=current_q_id).one_or_none().time_correct = time_c
        db.session.commit()
        return jsonify('success!')


@school.route('/save-member-quiz-data', methods=['POST'])
def save_member_quiz_data():
    if current_user.is_authenticated:
        if request.is_json:
            data = request.get_json()
            cat = data['category']
            total = data['total']
            total_correct = data['total_correct']
            date_today = date.today()

            entry = QuizList(
                category=cat,
                correct=total_correct,
                total=total,
                date_played=date_today,
                player_id=current_user.id
            )
            db.session.add(entry)
            db.session.commit()
            return jsonify('success!')
    else:
        return jsonify('User not logged in!')


@school.route('/certificate_download', methods=['GET', 'POST'])
def certificate_download():
    admin = db.session.query(Role).filter_by(name='admin').scalar()
    if request.method == 'POST' and request.is_json:
        data = request.get_json()
        if data['type'] == 'download-course-certificate':
            current_user_all_certificates = current_user.certificates
            course_uuid = data['course_uuid']
            p(len(current_user_all_certificates))
            if len(current_user_all_certificates) > 0:
                for c in current_user_all_certificates:
                    if int(c.course_uuid) == int(course_uuid):
                        certificate_path = c.path[1:]
                        p(certificate_path)
                        return send_file(certificate_path,
                                        as_attachment=True,
                                        download_name=os.path.basename(c.path)
                                        )
            else:
                return jsonify(status='error', message='Certificate not found!')
        if data['type'] == 'email-course-certificate':
            course_uuid = data['course_uuid']
            course_topic = db.session.query(Workshop).filter_by(uuid=course_uuid).scalar().topic
            current_user_email = current_user.email
            current_user_name = current_user.name
            current_user_all_certificates = current_user.certificates
            certificate_exists = False
            if len(current_user_all_certificates) > 0:
                for c in current_user_all_certificates:
                    if int(c.course_uuid) == int(course_uuid):
                        certificate_path = c.path[1:]
                        certificate_exists = True
                        break
                if not certificate_exists:
                    return jsonify(status='error', message='No certificate found!')
                else:
                    subject = f"Certificate for {course_topic} - WRITART STUDIO"
                    reply_back_email = 'writartstudios@gmail.com'
                    recipients_list = [current_user_email]
                    message_body = f"Hi {current_user_name},\n\nAttached is your certificate for {course_topic}.\n\nBest regards,\nWritart Studio"
                    attachment_file_path = certificate_path
                    send_email_with_pdf_attachment(subject, reply_back_email, recipients_list, message_body, attachment_file_path)
                    return jsonify(status='success', message='Email sent successfully!')
            else: 
                return jsonify(status='error', message='Certificate not found!')
            
    
        
    return render_template('certificate_download.html', logged_in=current_user.is_authenticated, admin=admin, current_year=current_year)


@school.route('/message_to_teacher', methods=['GET', 'POST'])
def message_to_teacher():
    if request.method == 'POST':
        if request.get_json:
            data = request.get_json()
            if data['type'] == 'send-message-to-teacher':
                course_uuid = data['course_uuid']
                course_topic = db.session.query(Workshop).filter_by(uuid=course_uuid).scalar().topic
                message = data['message']
                student_name = current_user.name
                student_uuid = current_user.uuid
                student_email = current_user.email
                student_phone = current_user.phone
                student_whatsapp = current_user.whatsapp
                subject = f"Message from {student_name}, course: {course_topic} - WRITART STUDIO"
                reply_back_email = student_email
                recipients_list = ['shwetabhartist@gmail.com']
                message_body = f"Hi Teacher,\n\n{message}\n\nBest regards,\n\n{student_name}\nUUID: {student_uuid}\nEmail: {student_email}\nPhone: {student_phone}\nWhatsApp: {student_whatsapp}\nCourse: {course_topic}"
                send_email_with_reply(subject, reply_back_email, recipients_list, message_body)
                return jsonify(status='success', message="Message sent successfully! You'll get a reply soon on your registered email.")

    return '', 204

@school.route('/enroll', methods=['GET', 'POST'])
def enroll():
    session['url'] = url_for('school.enroll')
    if current_user.is_authenticated:
        current_course_uuid = int(db.session.query(Tools).filter_by(keyword='current_course_uuid').scalar().data)
        current_course_topic = db.session.query(Workshop).filter_by(uuid=current_course_uuid).scalar().topic
        current_course_fee = db.session.query(Tools).filter_by(keyword='current_course_monthly_fee').scalar().data
        date_time_now = datetime.now().replace(microsecond=0)
        if request.method == 'POST':
            if request.form.get('submit') == 'confirm-payment':
                course_topic = request.form.get('topic')
                member_id = request.form.get('member-id')
                member_name = request.form.get('member-name')
                member_email = request.form.get('member-email')
                subject = f"Payment confirmation - {date_time_now}"
                body = f"{course_topic}\n\nMember Name: {member_name}\nMember ID: {member_id}\nMember-email: {member_email}"
                send_email_school(subject, ['shwetabhartist@gmail.com'], body, '', '')
                flash('Successfully submitted. You will be enrolled soon!', 'success')
        return render_template('enroll.html', logged_in=current_user.is_authenticated, current_year=current_year, current_course_topic=current_course_topic,
                               current_course_fee=current_course_fee)
    else:
        return redirect(url_for('account.login', instruction='Login first to continue'))


@school.route('/instructor')
def instructor():
    return render_template('instructor.html')


@school.route('/vision')
def vision():
    return render_template('vision.html')


@school.route('/t&c_school')
def terms_and_conditions_school():
    return render_template('t&c_school.html')


