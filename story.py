from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import openai
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///stories.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Configure OpenAI API
openai.api_key = os.getenv("OPENAI_API_KEY")

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    stories = db.relationship('Story', backref='author', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Story(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    content = db.Column(db.Text, nullable=False)
    length = db.Column(db.String(20), nullable=False)
    is_favorite = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'prompt': self.prompt,
            'content': self.content,
            'length': self.length,
            'is_favorite': self.is_favorite,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M')
        }

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        data = request.json
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        if not username or not email or not password:
            return jsonify({'success': False, 'error': 'All fields are required'}), 400
        
        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'error': 'Email already registered'}), 400
        
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        login_user(user)
        return jsonify({'success': True, 'redirect': url_for('dashboard')})
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.json
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return jsonify({'success': True, 'redirect': url_for('dashboard')})
        
        return jsonify({'success': False, 'error': 'Invalid username or password'}), 401
    
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/generate-story', methods=['POST'])
@login_required
def generate_story():
    try:
        data = request.json
        prompt = data.get('prompt', '')
        story_length = data.get('length', 'medium')
        title = data.get('title', f'Story by {current_user.username}')
        
        if not prompt:
            return jsonify({'success': False, 'error': 'Prompt cannot be empty'}), 400
        
        length_guidance = {
            'short': 'Write a short story (200-300 words).',
            'medium': 'Write a medium-length story (500-700 words).',
            'long': 'Write a long story (1000-1500 words).'
        }
        
        full_prompt = f"{length_guidance.get(story_length, length_guidance['medium'])} {prompt}"
        
        # Check if API key is set
        if not openai.api_key:
            # Demo mode - return a sample story
            demo_stories = {
                'short': f'The Adventure Begins\n\nIn a small village nestled between rolling hills, there lived a young dreamer. One morning, while exploring the nearby forest, they discovered an old map hidden beneath the roots of an ancient oak tree. The map promised riches and adventure. With courage in their heart and the map in hand, the dreamer set out on a journey that would change their life forever. Little did they know that the real treasure was the friends they would make along the way.',
                'medium': f'The Lost City\n\n{prompt}\n\nOur hero ventured deep into the jungle, following the cryptic clues from the ancient manuscript. Days turned into weeks as they navigated through dense vegetation, dangerous wildlife, and treacherous terrain. When all hope seemed lost, they stumbled upon moss-covered stone walls emerging from the dense forest. Their heart raced as they realized they had found it—the legendary lost city.\n\nAs they carefully made their way through the ruins, they discovered chambers filled with artifacts and inscriptions that told the story of a once-great civilization. The paintings on the walls depicted rituals, celebrations, and daily life from centuries ago. Every corner revealed new mysteries, each artifact a piece of a puzzle that had remained unsolved for generations.\n\nBut with great discovery came great responsibility. The hero realized that this place needed to be protected and preserved for future generations. They documented everything meticulously and made the decision to report their findings to the proper authorities.\n\nMonths later, the lost city became a site of archaeological wonder, attracting scholars and adventurers from around the world. And our hero? They continued their adventures, searching for the next mystery waiting to be unveiled.',
                'long': f'The Quest for Knowledge\n\n{prompt}\n\nChapter 1: The Discovery\nIn the grand library of the northern kingdom, a scholar named Alex spent countless hours surrounded by ancient books and forgotten manuscripts. One fateful evening, while cataloging the archive, they discovered a strange volume bound in leather that felt warm to the touch. The title was written in a script long abandoned by the kingdom, and its pages seemed to shimmer with an otherworldly glow.\n\nChapter 2: The Mystery Unfolds\nThe book contained maps, cryptic symbols, and references to a place known as the Eternal Archive—a legendary repository of all knowledge ever written. According to the text, this archive was hidden somewhere beyond the known world, accessible only to those pure of heart and strong of will. The more Alex read, the more they became convinced that finding this archive was their life\'s destiny.\n\nChapter 3: Gathering Allies\nAlex could not embark on this quest alone. They sought out companions: Morgan, a skilled warrior with a mysterious past; Elena, a wise mage with command over the elements; and Thomas, a cunning rogue with talents for solving puzzles. Together, they formed a formidable team, each bringing unique skills and perspectives.\n\nChapter 4: Trials and Tribulations\nThe journey was far from easy. They faced challenges that tested not only their physical abilities but also their faith in each other. Mountains that seemed impossible to climb, forests that whispered with ancient magic, and creatures that defied explanation blocked their path. Yet with each obstacle overcome, their bond grew stronger.\n\nChapter 5: The Revelation\nAfter months of arduous travel, they finally reached the edge of reality itself. There, hidden behind a veil of shimmering light, stood the Eternal Archive. But when they entered, they discovered something unexpected: the true knowledge they sought was not about facts or spells, but about the value of friendship, courage, and the human spirit.\n\nEpilogue: A New Beginning\nWith these newfound insights, Alex and their companions returned home as changed individuals. They spent the rest of their lives sharing what they\'d learned, proving that sometimes the greatest discoveries are not found in distant places, but within ourselves and through the bonds we share with others.'
            }
            
            story_content = demo_stories.get(story_length, demo_stories['medium'])
            
            # Save story to database
            story = Story(
                user_id=current_user.id,
                title=title,
                prompt=prompt,
                content=story_content,
                length=story_length
            )
            db.session.add(story)
            db.session.commit()
            
            return jsonify({'success': True, 'story': story_content, 'story_id': story.id, 'is_demo': True})
        
        # Real API call with OpenAI
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a creative storyteller."},
                {"role": "user", "content": full_prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        story_content = response['choices'][0]['message']['content']
        
        # Save story to database
        story = Story(
            user_id=current_user.id,
            title=title,
            prompt=prompt,
            content=story_content,
            length=story_length
        )
        db.session.add(story)
        db.session.commit()
        
        return jsonify({'success': True, 'story': story_content, 'story_id': story.id})
    
    except Exception as e:
        error_msg = str(e)
        if 'API key' in error_msg or 'authentication' in error_msg.lower():
            error_msg = 'OpenAI API key is invalid. Please set a valid OPENAI_API_KEY environment variable.'
        return jsonify({'success': False, 'error': error_msg}), 500

@app.route('/api/get-stories')
@login_required
def get_stories():
    stories = Story.query.filter_by(user_id=current_user.id).order_by(Story.created_at.desc()).all()
    return jsonify([story.to_dict() for story in stories])

@app.route('/api/delete-story/<int:story_id>', methods=['DELETE'])
@login_required
def delete_story(story_id):
    story = Story.query.get_or_404(story_id)
    
    if story.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    db.session.delete(story)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/toggle-favorite/<int:story_id>', methods=['POST'])
@login_required
def toggle_favorite(story_id):
    story = Story.query.get_or_404(story_id)
    
    if story.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    story.is_favorite = not story.is_favorite
    db.session.commit()
    return jsonify({'success': True, 'is_favorite': story.is_favorite})

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)