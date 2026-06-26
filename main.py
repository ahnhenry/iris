import os
import re, base64, uuid
from flask import Flask, render_template, redirect, url_for, request, session, jsonify
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from flask_mail import Mail, Message
from datetime import datetime
import sqlite3
UPLOAD_FOLDER = 'static/article-pictures'
UPLOAD_FOLDER_COVER = 'static/article-cover'
UPLOAD_FOLDER_DRAFT = 'static/draft-pictures'
UPLOAD_FOLDER_MAGAZINE = 'static/magazine_cover'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


app = Flask('iris')
app.secret_key = os.getenv("SECRET_KEY")
app.debug = True
DATABASE = 'database.db'
hp = PasswordHasher()
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'irismagazine.info@gmail.com'
app.config['MAIL_PASSWORD'] = os.getenv("MAIL_PASSWORD")
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB
mail = Mail(app)


@app.route('/accesserror')
def accesserror():
    return render_template('noaccess.html')

@app.route('/', methods = ['POST', 'GET'])
def index():
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM articles WHERE status='published' ORDER BY id DESC")
    articles = cursor.fetchall()
    articles_categories = []
    articles_authors = []
    if articles:
        for art in articles:
            category_id = art['category_id']
            author_id = art['author_id']
            cursor.execute("SELECT display_name FROM users WHERE id=?", (author_id,))
            result = cursor.fetchone()
            if result:
                articles_authors.append(result['display_name'])
            
            cursor.execute("SELECT name FROM categories WHERE id=?", (category_id,))
            articles_categories.append(cursor.fetchone()['name'])
    
    cursor.execute("SELECT * FROM magazines ORDER BY issue DESC")
    issues_check = cursor.fetchall()
    if issues_check:
        issues = issues_check

    
    if request.method == 'POST':
        email = request.form.get('email')
        if email:
            index_url = url_for('index', day=day, month=month, date=date, year=year, articles=articles, articles_authors=articles_authors, articles_categories=articles_categories, _external=True)
            unsub_url = url_for('unsubscribe', email=email, _external=True) 
            msg = Message("iris magazine Subscription Confirmation",
                        sender="irismagazine.info@gmail.com",
                        recipients=[email])
            msg.html = render_template('confirmation.html', email=email, unsub_url=unsub_url, index_url=index_url)
            mail.send(msg)
            cursor.execute("SELECT id FROM subscribed WHERE email=?", (email,))
            result = cursor.fetchone()
            if result:
                return render_template('index.html', day=day, month=month, date=date, year=year, articles=articles, articles_authors=articles_authors, articles_categories=articles_categories, error="Email already subscribed!", issue=issues_check)
            cursor.execute("INSERT INTO subscribed (email) VALUES (?)", (email,))
            connection.commit()
            return render_template('index.html', day=day, month=month, date=date, year=year, articles=articles, articles_authors=articles_authors, articles_categories=articles_categories, error="Successfully subscribed!", issue=issues_check)
        else:
            return render_template('index.html', day=day, month=month, date=date, year=year, articles=articles, articles_authors=articles_authors, articles_categories=articles_categories, error="Please enter a valid email address.", issue=issues_check)


    return render_template('index.html', day=day, month=month, date=date, year=year, articles=articles, articles_authors=articles_authors, articles_categories=articles_categories, issue=issues_check)


@app.route('/signin', methods=['GET', 'POST'])
def signin():
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('pass')

        cursor.execute("SELECT * FROM users where email=?", (email,))
        result = cursor.fetchone()
        if result is None:
                return render_template('signin.html', day=day, month=month, date=date, year=year, error="User does not exist.")

        stored_pass = result['password']
        if stored_pass:
                try:
                    hp.verify(stored_pass, password)
                    session['email'] = result['email']
                    session['role'] = result['role']
                    return redirect(url_for('index'))
                except VerifyMismatchError: 
                    return render_template('signin.html', day=day, month=month, date=date, year=year, error="Wrong Password", email=email)
                except InvalidHashError:
                    hashed = hp.hash(password)
                    cursor.execute("UPDATE users SET password=? WHERE email=?", (hashed, email))
                    connection.commit()
                    session['email'] = result['email']
                    session['role'] = result['role']
                    return redirect(url_for('index'))
                    

                

    return render_template('signin.html', day=day, month=month, date=date, year=year)

@app.route('/signup', methods = ['POST', 'GET'])
def signup():
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()
    
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        bio = request.form.get('bio')
        password = request.form.get('pass')
        password2 = request.form.get('pass2')

        if password != password2:
            return render_template('signup.html', day=day, month=month, date=date, year=year, error="Passwords do not match", name=name, email=email, bio=bio)
        
        cursor.execute("SELECT * FROM users where email=?", (email,))
        result = cursor.fetchone()
        if result is not None:
                return render_template('signup.html', day=day, month=month, date=date, year=year, error="User already attached to that email")
        
        hashed = hp.hash(password)
        cursor.execute("INSERT INTO users (email, password, display_name, bio, role) VALUES (?, ?, ?, ?, ?)", (email, hashed, name, bio, 'applicant'))
        connection.commit()
        session['email'] = email
        session['role'] = 'applicant'
        return redirect(url_for('index'))

    return render_template('signup.html', day=day, month=month, date=date, year=year)

@app.route('/applicants', methods = ['POST', 'GET'])
def applicants():
    if session.get('role') != 'admin':
        return redirect(url_for('accesserror'))
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()
    cursor.execute("SELECT email FROM users WHERE role=?", ("applicant",))
    applicants = cursor.fetchone()
    if applicants is None:
        error = "No applicants available."
        return render_template('applicants.html', day=day, month=month, date=date, year=year, error=error)
    return render_template('applicants.html', day=day, month=month, date=date, year=year, applicants=applicants)

@app.route('/approve_applicant/<email>', methods = ['POST', 'GET'])
def approve_applicant(email):
    if session.get('role') != 'admin':
        return redirect(url_for('accesserror'))
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()
    cursor.execute("UPDATE users SET role='editor' WHERE email=?", (email,))
    connection.commit()

    return redirect(url_for('applicants'))

@app.route('/category/<name>')
def category(name):
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("SELECT id FROM categories WHERE name=?", (name,))
    id = cursor.fetchone()['id']
    if id:
        cursor.execute("SELECT id, title, subtitle, cover, author_id FROM articles WHERE category_id=? ORDER BY id DESC", (id, ))
        articles = cursor.fetchall()
        if articles:
            articles_authors = []
            for art in articles:
                author_id = art['author_id']
                cursor.execute("SELECT display_name FROM users WHERE id=?", (author_id,))
                articles_authors.append(cursor.fetchone()['display_name'])

            return render_template('category.html', day=day, month=month, date=date, year=year, name=name, articles=articles, articles_authors=articles_authors)
        else:
            return render_template('category.html', day=day, month=month, date=date, year=year, name=name, error="No articles available yet.")
    
    return render_template('category.html', day=day, month=month, date=date, year=year)

@app.route('/yourarticles')
def yourarticles():
    if session.get('role') != 'editor':
        return redirect(url_for('accesserror'))
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    email = session.get('email')
    cursor.execute("SELECT Display_name, id FROM users WHERE email=?", (email,))
    result = cursor.fetchone()
    if result:
        id = result['id']
        name = result['Display_name']
        cursor.execute("SELECT id, title, subtitle, cover, category_id, status FROM articles WHERE author_id=? ORDER BY id DESC", (id, ))
        articles = cursor.fetchall()
        if articles:
            articles_categories = []
            for art in articles:
                category_id = art['category_id']              
                cursor.execute("SELECT name FROM categories WHERE id=?", (category_id,))
                articles_categories.append(cursor.fetchone()['name'])

            return render_template('yourarticles.html', day=day, month=month, date=date, year=year, name=name, articles=articles, articles_categories=articles_categories)
        else:
                return render_template('yourarticles.html', day=day, month=month, date=date, year=year, error="No articles available.")


    return render_template('yourarticles.html', day=day, month=month, date=date, year=year)

@app.route('/article/<id>')
def article(id):
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM articles WHERE id=? AND status='published' ", (id,))
    article = cursor.fetchone()
    if article:
        author_id = article['author_id']
        category_id = article['category_id']
        published_whole = datetime.strptime(article['published_at'], '%Y-%m-%d %H:%M:%S')
        published = published_whole.date().strftime("%B %d, %Y")
        print(published)
        cursor.execute("SELECT display_name FROM users WHERE id=?", (author_id,))
        author = cursor.fetchone()
        if author is None:
            author = 'Unknown'
        cursor.execute("SELECT name FROM categories WHERE id=?", (category_id,))
        category = cursor.fetchone()
        if category is None:
            category = 'Unknown'

        

    return render_template('article.html', day=day, month=month, date=date, year=year, article=article, published=published, author=author, category=category)

@app.route('/newarticle', methods = ['POST'])
def newarticle():
    if session.get('role') != 'editor':
        return redirect(url_for('accesserror'))
    
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year


    return render_template('newarticle.html', day=day, month=month, date=date, year=year)

@app.route('/upload', methods=['POST'])
def upload_image():
    if session.get('role') != 'editor':
        return redirect(url_for('accesserror'))
    if 'image' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['image']

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    filename = f"{uuid.uuid4()}.{file.filename.rsplit('.', 1)[-1].lower()}"
    file.save(os.path.join(UPLOAD_FOLDER, filename))

    return jsonify({'url': f'/static/uploads/{filename}'})


@app.route('/submit', methods=['POST', 'GET'])
def submit():
    if session.get('role') != 'editor':
        return redirect(url_for('accesserror'))
    
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year

    if request.method == 'POST':
        content = request.form.get('content', '')
        
        cover_file = request.files['cover']
        filename = f"{uuid.uuid4()}.{cover_file.filename.rsplit('.', 1)[-1].lower()}"
        cover_file.save(os.path.join(UPLOAD_FOLDER_COVER, filename))
        cover = f"/static/article-cover/{filename}"
        title = request.form['title']
        title_slug = title.lower().replace(' ', '-')
        subtitle = request.form['subtitle']
        category = request.form['category']
        connection = sqlite3.connect(DATABASE)
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        author_email = session.get('email')
        date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        pattern = r'<img src="data:image/(.*?);base64,(.*?)"'
        
        def save_image(match):
            ext = match.group(1)
            img_data = base64.b64decode(match.group(2))
            filename = f"{title_slug}-{uuid.uuid4()}.{ext}"
            with open(os.path.join(UPLOAD_FOLDER, filename), 'wb') as f:
                f.write(img_data)
            return f'<img src="/static/article-pictures/{filename}"'
        
        matches = re.findall(pattern, content)
        print("images found:", len(matches))
        content = re.sub(pattern, save_image, content)
        cursor.execute("SELECT id FROM users WHERE email=?", (author_email,))
        author = cursor.fetchone()
        if author:
            author_id = author['id']
        cursor.execute("SELECT id FROM categories WHERE name=?", (category,))
        category = cursor.fetchone()
        if category:
            category_id = category['id']
        cursor.execute("INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status, published_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (title, subtitle, content, cover, author_id, category_id, 'under review', date))
        connection.commit()
        connection.close()

        return redirect(url_for('index'))

    return render_template('newarticle.html', day=day, month=month, date=date, year=year)

@app.route('/draft', methods=['POST', 'GET'])
def draft():
    if session.get('role') != 'editor':
        return redirect(url_for('accesserror'))
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year

    if request.method == 'POST':
        content = request.form.get('content', '')
        
        cover_file = request.files['cover']
        filename = f"{uuid.uuid4()}.{cover_file.filename.rsplit('.', 1)[-1].lower()}"
        cover_file.save(os.path.join(UPLOAD_FOLDER_DRAFT, filename))
        cover = f"/static/draft-pictures/{filename}"
        title = request.form['title']
        title_slug = title.lower().replace(' ', '-')
        subtitle = request.form['subtitle']
        category = request.form['category']
        connection = sqlite3.connect(DATABASE)
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        author_email = session.get('email')


        pattern = r'<img src="data:image/(.*?);base64,(.*?)"'
        
        def save_image(match):
            ext = match.group(1)
            img_data = base64.b64decode(match.group(2))
            filename = f"DRAFT-{title_slug}-{uuid.uuid4()}.{ext}"
            with open(os.path.join(UPLOAD_FOLDER_DRAFT, filename), 'wb') as f:
                f.write(img_data)
            return f'<img src="/static/draft-pictures/{filename}"'
        
        content = re.sub(pattern, save_image, content)
        cursor.execute("SELECT id FROM users WHERE email=?", (author_email,))
        author = cursor.fetchone()
        if author:
            author_id = author['id']
        cursor.execute("SELECT id FROM categories WHERE name=?", (category,))
        category = cursor.fetchone()
        if category:
            category_id = category['id']
        cursor.execute("INSERT INTO articles (title, subtitle, body, cover, author_id, category_id, status) VALUES (?, ?, ?, ?, ?, ?, ?)", (title, subtitle, content, cover, author_id, category_id, 'draft'))
        connection.commit()
        connection.close()

        return redirect(url_for('index'))

    return render_template('newarticle.html', day=day, month=month, date=date, year=year)


@app.route('/submit_draft/<id>', methods=['POST', 'GET'])
def submit_draft(id):
    if session.get('role') != 'editor':
        return redirect(url_for('accesserror'))

    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()
    action = request.form.get('action')


    cursor.execute("SELECT * FROM articles WHERE id=?", (id,))
    articles = cursor.fetchone()
    articles = dict(articles) if articles else None
    if articles:
        cursor.execute("SELECT email FROM users WHERE id=?", (articles['author_id'],))
        author = cursor.fetchone()
        if author:
            if author['email'] != session.get('email'):
                return redirect('index')
            
    cursor.execute("SELECT comment FROM review_comment WHERE article_id=?", (id,))
    comment = cursor.fetchone()
    if comment is None:
        comment == 'None'
            
    if request.method == 'POST':
        content = request.form.get('content', '')
        
        cover_file = request.files['cover']
        filename = f"{uuid.uuid4()}.{cover_file.filename.rsplit('.', 1)[-1].lower()}"
        if action == 'submit':
            cover_file.save(os.path.join(UPLOAD_FOLDER_COVER, filename))
            cover = f"/static/article-cover/{filename}"
        else:
            cover_file.save(os.path.join(UPLOAD_FOLDER_DRAFT, filename))
            cover = f"/static/draft-pictures/{filename}"
        title = request.form['title']
        title_slug = title.lower().replace(' ', '-')
        subtitle = request.form['subtitle']
        category = request.form['category']
        date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        pattern = r'<img src="data:image/(.*?);base64,(.*?)"'
        if not cover_file or cover_file.filename == '':
            cover = articles['cover'] 

        def save_image(match):
            ext = match.group(1)
            img_data = base64.b64decode(match.group(2))
            filename = f"{title_slug}-{uuid.uuid4()}.{ext}"
            with open(os.path.join(UPLOAD_FOLDER, filename), 'wb') as f:
                f.write(img_data)
            return f'<img src="/static/article-pictures/{filename}"'
        
        content = re.sub(pattern, save_image, content)
        cursor.execute("SELECT id FROM categories WHERE name=?", (category,))
        category = cursor.fetchone()
        if category:
            category_id = category['id']
        if action == 'submit':
            cursor.execute("UPDATE articles SET title=?, subtitle=?, body=?, cover=?, category_id=?, status=?, published_at=? WHERE id=?", (title, subtitle, content, cover, category_id, 'under review', date, id))
        if action == 'draft':
            cursor.execute("UPDATE articles SET title=?, subtitle=?, body=?, cover=?, category_id=?, status=? WHERE id=?", (title, subtitle, content, cover, category_id, 'draft', id))
        connection.commit()
        connection.close()
        return redirect(url_for('index'))
    return render_template('updatearticle.html', day=day, month=month, date=date, year=year, articles=articles, comment=comment)

@app.route('/unsubscribe/<email>')
def unsubscribe(email):
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("DELETE FROM subscribed WHERE email=?", (email,))
    connection.commit()
    connection.close()

    return render_template('unsubscribed.html', email=email)

@app.route('/review')
def review():
    if session.get('role') != 'admin':
        return redirect(url_for('accesserror'))
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()
    
    cursor.execute("SELECT id, title, subtitle, cover, category_id, author_id, status FROM articles WHERE status=? ORDER BY id ASC", ('under review',))
    articles = cursor.fetchall()
    if articles:
        articles_categories = []
        articles_authors = []
        for art in articles:
            category_id = art['category_id']
            author_id = art['author_id']              
            cursor.execute("SELECT name FROM categories WHERE id=?", (category_id,))
            articles_categories.append(cursor.fetchone()['name'])
            cursor.execute("SELECT display_name FROM users WHERE id=?", (author_id,))
            articles_authors.append(cursor.fetchone()['display_name'])

        return render_template('articles_review.html', day=day, month=month, date=date, year=year, articles=articles, articles_categories=articles_categories, articles_authors=articles_authors)
        

    return render_template('articles_review.html', articles=articles, day=day, month=month, date=date, year=year)

@app.route('/review_article/<id>')
def review_article(id):
    if session.get('role') != 'admin':
        return redirect(url_for('accesserror'))
   
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM articles WHERE id=?", (id,))
    articles = cursor.fetchone()
    if articles:
        category_id = articles['category_id']
        
        cursor.execute("SELECT name FROM categories WHERE id=?", (category_id,))
        category = cursor.fetchone()

        author_id = articles['author_id']
        cursor.execute("SELECT display_name, email FROM users WHERE id=?", (author_id,))
        author = cursor.fetchone()

    return render_template('reviewing.html', category=category, author=author, articles=articles, day=day, month=month, date=date, year=year, id=id)

@app.route('/submit_review/<id>', methods=['POST', 'GET'])
def submit_review(id):
    if session.get('role') != 'admin':
        return redirect(url_for('accesserror'))
    print('DEBUG 1: in submit route')
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    if request.method == 'POST':
        comment = request.form.get('comment')
        action = request.form.get('action')
        if comment:
            cursor.execute("INSERT INTO review_comment (article_id, comment) VALUES (?, ?)", (id, comment))
        
        if 'submit' in request.form:
            cursor.execute('UPDATE articles SET status=? WHERE id=?', ('draft', id))
        elif 'publish' in request.form:
            cursor.execute('UPDATE articles SET status=? WHERE id=?', ('published', id))
            cursor.execute("SELECT email FROM subscribed")
            emails_list = cursor.fetchall()
            if emails_list:
                cursor.execute("SELECT cover, title, subtitle, author_id, category_id FROM articles WHERE id=?", (id,))
                article = cursor.fetchone()
                if article:
                    cover = article['cover']
                    cover_url = url_for('static', filename=f"uploads/{cover.split('/')[-1]}", _external=True)
                    title = article['title']
                    subtitle = article['subtitle']
                    author_id = article['author_id']
                    category_id = article['category_id']

                    cursor.execute("SELECT display_name FROM users WHERE id=?", (author_id,))
                    display_name = cursor.fetchone()
                    if display_name:
                        name = display_name['display_name']
                    cursor.execute("SELECT name FROM categories WHERE id=?", (category_id,))
                    category_name = cursor.fetchone()
                    if category_name:
                        category = category_name['name']
                emails = []
                for email in emails_list:
                    emails.append(email['email'])
                print("SUBSCRIBERS:")
                print(emails)
                article_url = url_for('article', id=id, _external=True)
                index_url = url_for('index', _external=True)
                unsub_url = url_for('unsubscribing', _external=True) 
                msg = Message("iris magazine NEW ARTICLE",
                            sender="irismagazine.info@gmail.com",
                            recipients=emails)
                msg.html = render_template('newarticlepromotion.html', cover_url=cover_url, title=title, subtitle=subtitle, name=name, category=category, article_url=article_url, unsub_url=unsub_url, index_url=index_url)
                mail.send(msg)
        
        connection.commit()

    return redirect(url_for('review'))

@app.route('/newmagazine', methods = ['POST', 'GET'])
def newmagazine():
    if session.get('role') != 'admin':
        return redirect(url_for('accesserror'))
    
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    if request.method == 'POST':
        cover_file = request.files['cover']
        filename = f"{uuid.uuid4()}.{cover_file.filename.rsplit('.', 1)[-1].lower()}"
        cover_file.save(os.path.join(UPLOAD_FOLDER_MAGAZINE, filename))
        cover = f"/static/magazine_cover/{filename}"
        name = request.form.get('name')
        number = request.form.get('number')
        month = request.form.get('month')
        year = request.form.get('year')
        link = request.form.get('link')

        cursor.execute("SELECT name FROM magazines WHERE issue=?", (number))
        exists = cursor.fetchone()
        if exists:
            error = f"The issue number {number} already exists (name: '{exists['name']}' )"
            return render_template('newmagazine.html', day=day, month=month, date=date, year=year, error=error)
        cursor.execute("INSERT INTO magazines (issue, cover, name, month, year, link) VALUES (?, ?, ?, ?, ?, ?)", (number, cover, name, month, year, link))
        connection.commit()
        connection.close()
        return redirect(url_for('index'))
    
    return render_template('newmagazine.html', day=day, month=month, date=date, year=year)

@app.route('/issues')
def issues():
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM magazines")
    issues = cursor.fetchall()
    if issues:
        return render_template('magazines.html', day=day, month=month, date=date, year=year, issues=issues)
    
    return render_template('magazines.html', day=day, month=month, date=date, year=year)

@app.route('/unsubscribing', methods=['POST', 'GET'])
def unsubscribing():
    if session.get('role') == ['admin', 'editor']:
        return redirect(url_for('accesserror'))
    
    today = datetime.now()
    day = today.strftime("%A")
    month = today.strftime("%B")
    date = today.day
    year = today.year
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()
    message =''
    
    if request.method == 'POST':
        email = request.form.get('email')
        print("TEST email:")
        print(email)
        if email:
            cursor.execute("SELECT email FROM subscribed where email=?", (email,))
            found = cursor.fetchone()
            if found is None:
                print("TEST IF found:")
                print(found)
                message = 'Email Not Found.'
                return render_template('unsubscribing.html', day=day, month=month, date=date, year=year, message=message)
            else:
                cursor.execute("DELETE FROM subscribed WHERE email=?", (email,))
                connection.commit()
                message = 'Unsubscribed successfully.'
                return render_template('unsubscribing.html', day=day, month=month, date=date, year=year, message=message)

    return render_template('unsubscribing.html', day=day, month=month, date=date, year=year, message=message)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/error')
def error():
    return render_template('error.html')

app.run(host='0.0.0.0', port=1010)