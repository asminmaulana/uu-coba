# Flask backend: API endpoints for login, students, tasks, submissions, quizzes, grading, file upload
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3, os, uuid, json
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(__file__)
UPLOAD_DIR = os.path.join(BASE_DIR, '..', 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)
DB_PATH = os.path.join(BASE_DIR, 'aalgroup.db')

app = Flask(__name__)
CORS(app)
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript('''
    CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, name TEXT, role TEXT, kelas TEXT, profile TEXT);
    CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT);
    CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, task_id INTEGER, file_path TEXT, score REAL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS quizzes (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, q_index INTEGER, q_text TEXT, a TEXT, b TEXT, c TEXT, d TEXT, e TEXT, ans TEXT, score REAL);
    CREATE TABLE IF NOT EXISTS quiz_answers (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, kind TEXT, answers TEXT);
    ''')
    conn.commit(); conn.close()

init_db()

@app.route('/api/seed', methods=['POST'])
def seed_demo():
    conn = get_db(); cur = conn.cursor()
    try:
        cur.execute("INSERT OR IGNORE INTO users (username,password,name,role,kelas) VALUES (?,?,?,?,?)",('admin','123','Administrator','admin','-'))
        cur.execute("INSERT OR IGNORE INTO users (username,password,name,role,kelas) VALUES (?,?,?,?,?)",('siswa1','123','Budi','siswa','X.1'))
        cur.execute("INSERT OR IGNORE INTO users (username,password,name,role,kelas) VALUES (?,?,?,?,?)",('siswa2','123','Ani','siswa','X.2'))
        conn.commit(); return jsonify({'ok':True})
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(); role=data.get('role'); username=data.get('username'); password=data.get('password')
    conn = get_db(); cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE username=? AND password=? AND role=?',(username,password, role))
    row = cur.fetchone(); conn.close()
    if not row: return jsonify({'error':'invalid credentials'}), 400
    user = dict(row)
    return jsonify({'user':{'id':user['id'],'username':user['username'],'name':user['name'],'kelas':user['kelas'],'profile':user['profile']}})

@app.route('/api/students', methods=['GET','POST'])
def api_students():
    conn = get_db(); cur = conn.cursor()
    if request.method=='GET':
        cur.execute("SELECT id,username,name,kelas,profile FROM users WHERE role='siswa'")
        rows = [dict(r) for r in cur.fetchall()]; conn.close(); return jsonify({'students':rows})
    data = request.get_json(); name=data.get('name'); username=data.get('username'); kelas=data.get('kelas'); password=data.get('password')
    cur.execute("INSERT INTO users (username,password,name,role,kelas) VALUES (?,?,?,?,?)",(username,password,name,'siswa',kelas))
    conn.commit(); conn.close(); return jsonify({'ok':True})

@app.route('/api/students/<int:sid>', methods=['DELETE'])
def del_student(sid):
    conn=get_db(); cur=conn.cursor(); cur.execute('DELETE FROM users WHERE id=?',(sid,)); conn.commit(); conn.close(); return jsonify({'ok':True})

@app.route('/api/tasks', methods=['GET','POST'])
def api_tasks():
    conn=get_db(); cur=conn.cursor()
    if request.method=='GET': cur.execute('SELECT * FROM tasks'); rows=[dict(r) for r in cur.fetchall()]; conn.close(); return jsonify({'tasks':rows})
    data=request.get_json(); title=data.get('title'); cur.execute('INSERT INTO tasks (title) VALUES (?)',(title,)); conn.commit(); conn.close(); return jsonify({'ok':True})

@app.route('/api/tasks/<int:tid>', methods=['DELETE'])
def del_task(tid): conn=get_db();cur=conn.cursor();cur.execute('DELETE FROM tasks WHERE id=?',(tid,));conn.commit();conn.close();return jsonify({'ok':True})

@app.route('/api/upload_profile', methods=['POST'])
def upload_profile():
    f = request.files.get('file'); sid = request.form.get('student_id')
    if not f or not sid: return jsonify({'error':'missing'}),400
    filename = secure_filename(str(uuid.uuid4()) + '_' + f.filename)
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename); f.save(path)
    conn=get_db(); cur=conn.cursor(); cur.execute('UPDATE users SET profile=? WHERE id=?',('/uploads/'+filename, sid)); conn.commit(); conn.close();
    return jsonify({'ok':True,'url':'/uploads/'+filename})

@app.route('/uploads/<path:filename>')
def uploaded(filename):
    full = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(full):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    return ('Not found',404)

@app.route('/api/submit', methods=['POST'])
def submit_task():
    f = request.files.get('file'); student_id = request.form.get('student_id'); task_id = request.form.get('task_id')
    if not f: return jsonify({'error':'missing file'}),400
    filename = secure_filename(str(uuid.uuid4()) + '_' + f.filename); f.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    conn=get_db(); cur=conn.cursor(); cur.execute('INSERT INTO submissions (student_id,task_id,file_path) VALUES (?,?,?)',(student_id,task_id,'/uploads/'+filename)); conn.commit(); conn.close(); return jsonify({'ok':True})

@app.route('/api/submissions', methods=['GET'])
def api_submissions():
    conn=get_db(); cur=conn.cursor(); cur.execute('''SELECT s.id,s.student_id,s.task_id,s.file_path,s.score,u.name,u.kelas,t.title as task_title FROM submissions s JOIN users u ON u.id=s.student_id JOIN tasks t ON t.id=s.task_id''')
    rows=[dict(r) for r in cur.fetchall()]; conn.close();
    for r in rows: r['file_url']=r['file_path'];
    return jsonify({'submissions':rows})

@app.route('/api/submissions/<int:sid>', methods=['PUT'])
def score_submission(sid):
    data=request.get_json(); score = data.get('score')
    conn=get_db(); cur=conn.cursor(); cur.execute('UPDATE submissions SET score=? WHERE id=?',(score,sid)); conn.commit(); conn.close(); return jsonify({'ok':True})

@app.route('/api/quizzes', methods=['GET'])
def get_quizzes():
    conn=get_db(); cur=conn.cursor(); cur.execute("SELECT * FROM quizzes"); rows=[dict(r) for r in cur.fetchall()]; conn.close(); q={ 'ul1':[], 'ul2':[] }
    for r in rows:
        kind = 'ul1' if r['kind']=='ul1' else 'ul2'
        q[kind].append({ 'q':r['q_text'],'a':r['a'],'b':r['b'],'c':r['c'],'d':r['d'],'e':r['e'],'ans':r['ans'],'score':r['score'] })
    return jsonify({'quizzes':q})

@app.route('/api/quizzes/<kind>', methods=['POST','DELETE'])
def save_quizzes(kind):
    conn=get_db(); cur=conn.cursor()
    if request.method=='DELETE': cur.execute('DELETE FROM quizzes WHERE kind=?',(kind,)); conn.commit(); conn.close(); return jsonify({'ok':True})
    data=request.get_json(); questions=data.get('questions',[])
    cur.execute('DELETE FROM quizzes WHERE kind=?',(kind,))
    for i,q in enumerate(questions): cur.execute('INSERT INTO quizzes (kind,q_index,q_text,a,b,c,d,e,ans,score) VALUES (?,?,?,?,?,?,?,?,?,?)',(kind,i,q.get('q'),q.get('a'),q.get('b'),q.get('c'),q.get('d'),q.get('e'),q.get('ans'),q.get('score')))
    conn.commit(); conn.close(); return jsonify({'ok':True})

@app.route('/api/submit_quiz', methods=['POST'])
def submit_quiz():
    data=request.get_json(); student_id=data.get('student_id'); kind=data.get('kind'); answers=data.get('answers')
    conn=get_db(); cur=conn.cursor()
    cur.execute('INSERT INTO quiz_answers (student_id,kind,answers) VALUES (?,?,?)',(student_id,kind,json.dumps(answers)))
    conn.commit(); conn.close(); return jsonify({'ok':True})

@app.route('/api/grades', methods=['GET'])
def grades():
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT id,name,kelas FROM users WHERE role='siswa'")
    students = [dict(r) for r in cur.fetchall()]
    out=[]
    for s in students:
        sid = s['id']
        cur.execute('SELECT score FROM submissions WHERE student_id=?',[sid]); subs=cur.fetchall(); tugas = float(sum([x['score'] for x in subs]))/len(subs) if subs else 0.0
        def compute(kind):
            cur.execute('SELECT q_index,ans,score FROM quizzes WHERE kind=? ORDER BY q_index',(kind,))
            qrows=cur.fetchall(); cur.execute('SELECT answers FROM quiz_answers WHERE student_id=? AND kind=? ORDER BY id DESC',(sid,kind)); ar=cur.fetchone()
            if not qrows or not ar: return 0.0
            ansdic=json.loads(ar['answers'])
            total=0; got=0
            for i,q in enumerate(qrows): total+=q['score']; if ansdic.get(str(i), '')==q['ans']: got+=q['score']
            return (got/total*100) if total>0 else 0.0
        ul1 = compute('ul1'); ul2 = compute('ul2'); total = (tugas + ul1 + ul2)/3.0
        out.append({'id':sid,'name':s['name'],'kelas':s['kelas'],'tugas':tugas,'ul1':ul1,'ul2':ul2,'total':total})
    conn.close(); return jsonify({'grades':out})

if __name__=='__main__':
    print('Starting server on http://127.0.0.1:5000')
    app.run(debug=True)
