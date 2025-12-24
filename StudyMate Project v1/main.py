from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import os
import socket
from datetime import datetime
from werkzeug.utils import secure_filename
from flask_socketio import SocketIO, emit, join_room, leave_room
import json

app = Flask(__name__)
app.secret_key = 'supersecretkey'

# Initialize Socket.IO for real-time communication
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Configure upload folder for profile pictures
UPLOAD_FOLDER = 'static/uploads/profiles'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max file size

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_NAME = "studymate.db"

# --- Initialize Database ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Drop tables if needed (optional during development)
    # c.execute("DROP TABLE IF EXISTS willingness")
    # c.execute("DROP TABLE IF EXISTS topics")
    # c.execute("DROP TABLE IF EXISTS users")

    # Create users table
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            profession TEXT NOT NULL,
            name TEXT NOT NULL
        )
    """)

    # Create topics table
    c.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            duration TEXT NOT NULL,
            created_by INTEGER NOT NULL,
            created_at TIMESTAMP,
            scheduled_datetime TEXT,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    """)

    # Ensure optional category column exists on topics
    try:
        c.execute("PRAGMA table_info(topics)")
        cols = [row[1] for row in c.fetchall()]
        if 'category' not in cols:
            c.execute("ALTER TABLE topics ADD COLUMN category TEXT")
    except Exception:
        pass

    # Create willingness table to track users willing to join topics
    c.execute("""
        CREATE TABLE IF NOT EXISTS willingness (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (topic_id) REFERENCES topics(id),
            UNIQUE(user_id, topic_id)
        )
    """)

    # Create ratings table (0..5, 0.5 steps allowed)
    c.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic_id INTEGER NOT NULL,
            rating REAL NOT NULL CHECK (rating >= 0 AND rating <= 5),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (topic_id) REFERENCES topics(id),
            UNIQUE(user_id, topic_id)
        )
    """)

    # Ensure feedback column exists on ratings
    try:
        c.execute("PRAGMA table_info(ratings)")
        rcols = [row[1] for row in c.fetchall()]
        if 'feedback' not in rcols:
            c.execute("ALTER TABLE ratings ADD COLUMN feedback TEXT")
    except Exception:
        pass

    # Create events table for custom user events
    c.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            event_date TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Ensure profile_picture column exists on users
    try:
        c.execute("PRAGMA table_info(users)")
        user_cols = [row[1] for row in c.fetchall()]
        if 'profile_picture' not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN profile_picture TEXT")
        if 'bio' not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN bio TEXT")
        if 'last_active' not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN last_active TIMESTAMP")
    except Exception:
        pass

    # Ensure session_start and session_end columns exist on topics
    try:
        c.execute("PRAGMA table_info(topics)")
        topic_cols = [row[1] for row in c.fetchall()]
        if 'session_start' not in topic_cols:
            c.execute("ALTER TABLE topics ADD COLUMN session_start TEXT")
        if 'session_end' not in topic_cols:
            c.execute("ALTER TABLE topics ADD COLUMN session_end TEXT")
    except Exception:
        pass

    # Create sessions table for video sessions
    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER NOT NULL,
            room_id TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ended_at TIMESTAMP,
            recording_url TEXT,
            is_active INTEGER DEFAULT 1,
            FOREIGN KEY (topic_id) REFERENCES topics(id)
        )
    """)

    # Create chat_messages table
    c.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Create session_participants table
    c.execute("""
        CREATE TABLE IF NOT EXISTS session_participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            left_at TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Create whiteboard_data table
    c.execute("""
        CREATE TABLE IF NOT EXISTS whiteboard_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            canvas_data TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        )
    """)

    conn.commit()
    conn.close()

# --- Routes ---

@app.route('/')
def landing():
    return render_template('landing.html')


def is_session_ended(scheduled_datetime, session_end):
    """Check if a session has ended based on scheduled date and end time"""
    if not scheduled_datetime or not session_end:
        return False
    
    try:
        # Parse the scheduled datetime
        for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M']:
            try:
                dt = datetime.strptime(str(scheduled_datetime), fmt)
                # Extract date part
                date_str = dt.strftime('%Y-%m-%d')
                # Combine with end time
                end_datetime_str = f"{date_str} {session_end}"
                end_datetime = datetime.strptime(end_datetime_str, '%Y-%m-%d %H:%M')
                
                # Check if current time is past the end time
                return datetime.now() > end_datetime
            except ValueError:
                continue
        return False
    except:
        return False

@app.route('/home')
def home():
    if 'user' not in session:
        return redirect(url_for('landing'))

    user = session['user']
    
    # Check if admin user
    if user.get('is_admin'):
        return redirect(url_for('admin_home'))
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get all topics with willingness, rating aggregates and scheduled date
    # topics structure: [id, title, description, duration, created_by, created_at, scheduled_datetime, username, name, willingness_count, category, avg_rating, ratings_count]
    c.execute("""
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at,
               t.scheduled_datetime, u.username, u.name,
               COUNT(DISTINCT w.id) as willingness_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               COUNT(r.id) as ratings_count,
               t.session_start, t.session_end
        FROM topics t
        LEFT JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        GROUP BY t.id
        ORDER BY t.created_at DESC
    """)
    raw_topics = c.fetchall()
    
    # Filter topics: remove ended sessions from available topics and format
    topics = []
    now = datetime.now()
    for topic in raw_topics:
        topic_list = list(topic)
        
        # Check if session has ended BEFORE formatting
        # topic_list[6] = scheduled_datetime, topic_list[13] = session_start, topic_list[14] = session_end
        if is_session_ended(topic_list[6], topic_list[14]):
            # Skip ended sessions from available topics
            continue
        
        original_scheduled = topic_list[6]  # Keep original for date check
        
        if topic_list[5]:  # created_at exists
            try:
                # Try different formats
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                    try:
                        dt = datetime.strptime(str(topic_list[5]), fmt)
                        topic_list[5] = dt.strftime('%b %d at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[5] = str(topic_list[5])
        
        # Format scheduled_datetime and check if date has passed
        can_feedback = True  # Default: can give feedback if no scheduled date
        if topic_list[6]:  # scheduled_datetime exists
            try:
                # Try different formats
                for fmt in ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']:
                    try:
                        dt = datetime.strptime(str(topic_list[6]), fmt)
                        topic_list[6] = dt.strftime('%b %d, %Y at %I:%M %p')
                        # Check if scheduled date has passed
                        can_feedback = now >= dt
                        break
                    except ValueError:
                        continue
            except:
                topic_list[6] = str(topic_list[6])
        
        # Normalize rating fields (avg may be None)
        if topic_list[11] is None:
            topic_list[11] = 0.0
        
        # Add can_feedback flag (append to topic_list)
        topic_list.append(can_feedback)
        topics.append(tuple(topic_list))
    
    # Get user's topics with willingness count and ratings
    # my_topics structure: [id, title, description, duration, created_by, created_at, scheduled_datetime, willingness_count, category, avg_rating, ratings_count]
    c.execute("""
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               COUNT(DISTINCT w.id) as willingness_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               COUNT(r.id) as ratings_count,
               t.session_start, t.session_end
        FROM topics t
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        WHERE t.created_by = ?
        GROUP BY t.id
        ORDER BY t.created_at DESC
    """, (user['id'],))
    raw_my_topics = c.fetchall()
    
    # Format my_topics timestamps
    my_topics = []
    for topic in raw_my_topics:
        topic_list = list(topic)
        if topic_list[5]:  # created_at exists
            try:
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                    try:
                        dt = datetime.strptime(str(topic_list[5]), fmt)
                        topic_list[5] = dt.strftime('%b %d at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[5] = str(topic_list[5])
        
        # Format scheduled_datetime
        if topic_list[6]:
            try:
                for fmt in ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']:
                    try:
                        dt = datetime.strptime(str(topic_list[6]), fmt)
                        topic_list[6] = dt.strftime('%b %d, %Y at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[6] = str(topic_list[6])
        
        # Normalize rating fields
        if topic_list[9] is None:
            topic_list[9] = 0.0
        my_topics.append(tuple(topic_list))
    
    # Get willingness counts for user
    c.execute("SELECT topic_id FROM willingness WHERE user_id = ?", (user['id'],))
    my_willingness = [row[0] for row in c.fetchall()]
    
    # Get list of willing users for each topic
    willing_users = {}
    # Get list of ratings + feedback for each topic
    topic_ratings = {}
    for topic in my_topics:
        # Willing users
        c.execute("""
            SELECT u.name, u.username
            FROM willingness w
            JOIN users u ON w.user_id = u.id
            WHERE w.topic_id = ?
        """, (topic[0],))
        willing_users[topic[0]] = [{'name': row[0], 'email': row[1]} for row in c.fetchall()]

        # Ratings and feedback
        c.execute("""
            SELECT u.name, r.rating, IFNULL(r.feedback, ''), r.created_at
            FROM ratings r
            JOIN users u ON r.user_id = u.id
            WHERE r.topic_id = ?
            ORDER BY r.created_at DESC
        """, (topic[0],))
        rows = c.fetchall()
        # Format created_at to readable 12-hour time
        formatted = []
        for name, rating, feedback, created_at in rows:
            ts = str(created_at) if created_at is not None else ''
            try:
                dt = None
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                    try:
                        from datetime import datetime as _dt
                        dt = _dt.strptime(ts, fmt)
                        break
                    except ValueError:
                        continue
                created_str = dt.strftime('%b %d at %I:%M %p') if dt else ts
            except Exception:
                created_str = ts
            formatted.append({'name': name, 'rating': rating, 'feedback': feedback, 'when': created_str})
        topic_ratings[topic[0]] = formatted
    
    # Get completed topics (topics where user has given a rating OR scheduled session has passed)
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get current datetime
    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    c.execute("""
        SELECT DISTINCT t.id, t.title, t.description, t.duration, t.created_by, t.created_at,
               t.scheduled_datetime, u.username, u.name, 
               IFNULL(r.rating, 0) as rating, 
               IFNULL(r.feedback, '') as feedback, 
               IFNULL(r.created_at, '') as rated_at,
               ROUND(AVG(r2.rating), 2) as avg_rating, 
               COUNT(r2.id) as ratings_count,
               t.session_start, t.session_end
        FROM topics t
        JOIN users u ON t.created_by = u.id
        LEFT JOIN ratings r ON t.id = r.topic_id AND r.user_id = ?
        LEFT JOIN ratings r2 ON t.id = r2.topic_id
        WHERE (
            -- User has rated this topic
            r.id IS NOT NULL
            OR
            -- User joined this topic AND has scheduled datetime
            (EXISTS(SELECT 1 FROM willingness w WHERE w.topic_id = t.id AND w.user_id = ?)
             AND t.scheduled_datetime IS NOT NULL)
            OR
            -- User created this topic AND has scheduled datetime
            (t.created_by = ? AND t.scheduled_datetime IS NOT NULL)
        )
        GROUP BY t.id
        ORDER BY t.scheduled_datetime DESC
    """, (user['id'], user['id'], user['id']))
    raw_completed = c.fetchall()
    
    # Format completed topics and filter by session end time
    completed_topics = []
    for topic in raw_completed:
        topic_list = list(topic)
        
        # Check if we should include this topic in completed
        # Include if: user has rated OR session has ended
        has_rated = topic_list[9] > 0 if topic_list[9] else False
        
        # Check if session has ended
        session_ended = False
        if topic_list[15] if len(topic_list) > 15 else None:
            # Has end time - use it
            session_ended = is_session_ended(topic_list[6], topic_list[15])
        elif topic_list[6]:
            # No end time but has scheduled datetime - check if scheduled time has passed
            try:
                for fmt in ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']:
                    try:
                        dt = datetime.strptime(str(topic_list[6]), fmt)
                        session_ended = datetime.now() > dt
                        break
                    except ValueError:
                        continue
            except:
                pass
        
        # Skip if user hasn't rated AND session hasn't ended yet
        if not has_rated and not session_ended:
            continue
        
        # Format created_at
        if topic_list[5]:
            try:
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                    try:
                        dt = datetime.strptime(str(topic_list[5]), fmt)
                        topic_list[5] = dt.strftime('%b %d at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[5] = str(topic_list[5])
        
        # Format scheduled_datetime
        if topic_list[6]:
            try:
                for fmt in ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']:
                    try:
                        dt = datetime.strptime(str(topic_list[6]), fmt)
                        topic_list[6] = dt.strftime('%b %d, %Y at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[6] = str(topic_list[6])
        
        # Format rated_at
        if topic_list[11]:
            try:
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                    try:
                        dt = datetime.strptime(str(topic_list[11]), fmt)
                        topic_list[11] = dt.strftime('%b %d at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[11] = str(topic_list[11])
        
        # Normalize avg_rating
        if topic_list[12] is None:
            topic_list[12] = 0.0
        
        completed_topics.append(tuple(topic_list))
    
    # Get joined classes (topics user has marked willing to join)
    c.execute("""
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at,
               t.scheduled_datetime, u.username, u.name,
               COUNT(DISTINCT w.id) as participant_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               COUNT(r.id) as ratings_count
        FROM willingness w
        JOIN topics t ON w.topic_id = t.id
        JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w2 ON t.id = w2.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        WHERE w.user_id = ?
        GROUP BY t.id
        ORDER BY t.created_at DESC
    """, (user['id'],))
    raw_joined = c.fetchall()
    
    # Format joined classes
    joined_classes = []
    for topic in raw_joined:
        topic_list = list(topic)
        # Format created_at
        if topic_list[5]:
            try:
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                    try:
                        dt = datetime.strptime(str(topic_list[5]), fmt)
                        topic_list[5] = dt.strftime('%b %d at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[5] = str(topic_list[5])
        
        # Format scheduled_datetime
        if topic_list[6]:
            try:
                for fmt in ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M']:
                    try:
                        dt = datetime.strptime(str(topic_list[6]), fmt)
                        topic_list[6] = dt.strftime('%b %d, %Y at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                topic_list[6] = str(topic_list[6])
        
        # Normalize avg_rating
        if topic_list[11] is None:
            topic_list[11] = 0.0
        
        joined_classes.append(tuple(topic_list))
    
    # Get calendar events (scheduled topics + custom events)
    # Get topics user created or joined with scheduled dates
    c.execute("""
        SELECT t.id, t.title, t.scheduled_datetime, 'topic' as event_type, u.name as creator
        FROM topics t
        JOIN users u ON t.created_by = u.id
        WHERE t.scheduled_datetime IS NOT NULL
        AND (t.created_by = ? OR EXISTS(SELECT 1 FROM willingness w WHERE w.topic_id = t.id AND w.user_id = ?))
    """, (user['id'], user['id']))
    topic_events = c.fetchall()
    
    # Get custom events
    c.execute("""
        SELECT id, title, event_date, 'event' as event_type, '' as creator
        FROM events
        WHERE user_id = ?
    """, (user['id'],))
    custom_events = c.fetchall()
    
    # Combine and format calendar events
    calendar_events = []
    for event in topic_events + custom_events:
        event_dict = {
            'id': event[0],
            'title': event[1],
            'date': event[2],
            'type': event[3],
            'creator': event[4] if len(event) > 4 else ''
        }
        calendar_events.append(event_dict)
    
    # Get profile statistics
    # Topics created count
    c.execute("SELECT COUNT(*) FROM topics WHERE created_by = ?", (user['id'],))
    topics_created_count = c.fetchone()[0]
    
    # Topics joined count
    c.execute("SELECT COUNT(*) FROM willingness WHERE user_id = ?", (user['id'],))
    topics_joined_count = c.fetchone()[0]
    
    # Ratings given count
    c.execute("SELECT COUNT(*) FROM ratings WHERE user_id = ?", (user['id'],))
    ratings_given_count = c.fetchone()[0]
    
    profile_stats = {
        'topics_created': topics_created_count,
        'topics_joined': topics_joined_count,
        'ratings_given': ratings_given_count
    }
    
    conn.close()

    return render_template('home.html',
                           user=user,
                           topics=topics,
                           my_topics=my_topics,
                           my_willingness=my_willingness,
                           willing_users=willing_users,
                           topic_ratings=topic_ratings,
                           completed_topics=completed_topics,
                           joined_classes=joined_classes,
                           calendar_events=calendar_events,
                           profile_stats=profile_stats)

@app.route('/profile')
def profile_page():
    if 'user' not in session:
        return redirect(url_for('landing'))
    
    user = session['user']
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get updated user data including bio and last_active
    c.execute("SELECT bio, last_active, profile_picture FROM users WHERE id = ?", (user['id'],))
    user_data = c.fetchone()
    if user_data:
        user['bio'] = user_data[0] if user_data[0] else ''
        user['last_active'] = user_data[1] if user_data[1] else ''
        if user_data[2]:
            user['profile_picture'] = user_data[2]
    
    # Get profile statistics
    c.execute("SELECT COUNT(*) FROM topics WHERE created_by = ?", (user['id'],))
    topics_created_count = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM willingness WHERE user_id = ?", (user['id'],))
    topics_joined_count = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM ratings WHERE user_id = ?", (user['id'],))
    ratings_given_count = c.fetchone()[0]
    
    # Get average rating received on user's topics
    c.execute("""
        SELECT ROUND(AVG(r.rating), 2)
        FROM ratings r
        JOIN topics t ON r.topic_id = t.id
        WHERE t.created_by = ?
    """, (user['id'],))
    avg_rating_received = c.fetchone()[0] or 0.0
    
    # Get count of upcoming sessions
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    c.execute("""
        SELECT COUNT(DISTINCT t.id)
        FROM topics t
        LEFT JOIN willingness w ON t.id = w.topic_id
        WHERE t.scheduled_datetime >= ?
        AND (t.created_by = ? OR w.user_id = ?)
    """, (now_str, user['id'], user['id']))
    upcoming_sessions_count = c.fetchone()[0]
    
    profile_stats = {
        'topics_created': topics_created_count,
        'topics_joined': topics_joined_count,
        'ratings_given': ratings_given_count,
        'avg_rating_received': avg_rating_received,
        'upcoming_sessions': upcoming_sessions_count
    }
    
    # Get recent activity (topics created, joined, and ratings)
    recent_activities = []
    
    # Get recently created topics
    c.execute("""
        SELECT title, created_at, 'Created Topic' as action, 'Topic' as type
        FROM topics
        WHERE created_by = ?
        ORDER BY created_at DESC
        LIMIT 5
    """, (user['id'],))
    created = c.fetchall()
    
    # Get recently joined topics
    c.execute("""
        SELECT t.title, w.created_at, 'Joined Class' as action, 'Class' as type
        FROM willingness w
        JOIN topics t ON w.topic_id = t.id
        WHERE w.user_id = ?
        ORDER BY w.created_at DESC
        LIMIT 5
    """, (user['id'],))
    joined = c.fetchall()
    
    # Get recent ratings
    c.execute("""
        SELECT t.title, r.created_at, 'Rated Session' as action, 'Rating' as type
        FROM ratings r
        JOIN topics t ON r.topic_id = t.id
        WHERE r.user_id = ?
        ORDER BY r.created_at DESC
        LIMIT 5
    """, (user['id'],))
    rated = c.fetchall()
    
    # Combine and format all activities
    for activity in created + joined + rated:
        formatted_date = ''
        if activity[1]:
            try:
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                    try:
                        dt = datetime.strptime(str(activity[1]), fmt)
                        # Calculate relative time
                        time_diff = datetime.now() - dt
                        if time_diff.days > 0:
                            if time_diff.days == 1:
                                formatted_date = '1 day ago'
                            else:
                                formatted_date = f'{time_diff.days} days ago'
                        elif time_diff.seconds >= 3600:
                            hours = time_diff.seconds // 3600
                            formatted_date = f'{hours} hour{"s" if hours > 1 else ""} ago'
                        elif time_diff.seconds >= 60:
                            minutes = time_diff.seconds // 60
                            formatted_date = f'{minutes} minute{"s" if minutes > 1 else ""} ago'
                        else:
                            formatted_date = 'Just now'
                        break
                    except ValueError:
                        continue
            except:
                formatted_date = str(activity[1])
        
        recent_activities.append({
            'title': activity[0],
            'date': formatted_date,
            'action': activity[2],
            'type': activity[3]
        })
    
    # Sort by actual date (most recent first) and limit to 10
    recent_activities = sorted(recent_activities, key=lambda x: x['date'], reverse=False)[:10]
    
    conn.close()
    
    return render_template('profile.html', user=user, profile_stats=profile_stats, recent_topics=recent_activities)

@app.route('/calendar')
def calendar_page():
    if 'user' not in session:
        return redirect(url_for('landing'))
    
    user = session['user']
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get calendar events (scheduled topics + custom events)
    c.execute("""
        SELECT t.id, t.title, t.scheduled_datetime, 'topic' as event_type, u.name as creator,
               t.session_start, t.session_end, t.description,
               COUNT(DISTINCT w.id) as participant_count
        FROM topics t
        JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        WHERE t.scheduled_datetime IS NOT NULL
        AND (t.created_by = ? OR EXISTS(SELECT 1 FROM willingness w2 WHERE w2.topic_id = t.id AND w2.user_id = ?))
        GROUP BY t.id
    """, (user['id'], user['id']))
    topic_events = c.fetchall()
    
    # Get custom events
    c.execute("""
        SELECT id, title, event_date, 'event' as event_type, '' as creator,
               '' as session_start, '' as session_end, description, 0 as participant_count
        FROM events
        WHERE user_id = ?
    """, (user['id'],))
    custom_events = c.fetchall()
    
    # Combine and format calendar events
    now = datetime.now()
    upcoming_events = []
    past_events = []
    
    for event in topic_events + custom_events:
        # Format date
        formatted_date = ''
        raw_date = event[2]
        event_datetime = None
        
        if raw_date:
            try:
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M', '%Y-%m-%d']:
                    try:
                        event_datetime = datetime.strptime(str(raw_date), fmt)
                        formatted_date = event_datetime.strftime('%b %d, %Y at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                formatted_date = str(raw_date)
        
        # Determine if event is past or upcoming
        is_past = False
        if event_datetime:
            # Check if session has ended
            if event[3] == 'topic' and event[6]:  # Has session_end
                try:
                    date_str = event_datetime.strftime('%Y-%m-%d')
                    end_datetime_str = f"{date_str} {event[6]}"
                    end_datetime = datetime.strptime(end_datetime_str, '%Y-%m-%d %H:%M')
                    is_past = now > end_datetime
                except:
                    is_past = now > event_datetime
            else:
                is_past = now > event_datetime
        
        event_dict = {
            'id': event[0],
            'title': event[1],
            'date': event[2],
            'formatted_date': formatted_date,
            'type': event[3],
            'creator': event[4] if len(event) > 4 else '',
            'session_start': event[5] if len(event) > 5 else '',
            'session_end': event[6] if len(event) > 6 else '',
            'description': event[7] if len(event) > 7 else '',
            'participant_count': event[8] if len(event) > 8 else 0,
            'sort_date': event_datetime,
            'is_past': is_past
        }
        
        if is_past:
            past_events.append(event_dict)
        else:
            upcoming_events.append(event_dict)
    
    # Sort upcoming events (earliest first), past events (most recent first)
    upcoming_events = sorted(upcoming_events, key=lambda x: x['sort_date'] if x['sort_date'] else datetime.max)
    past_events = sorted(past_events, key=lambda x: x['sort_date'] if x['sort_date'] else datetime.min, reverse=True)
    
    conn.close()
    
    return render_template('calendar.html', user=user, upcoming_events=upcoming_events, past_events=past_events)

# API endpoint for real-time calendar updates
@app.route('/api/calendar_events')
def api_calendar_events():
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user = session['user']
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get calendar events (scheduled topics)
    c.execute("""
        SELECT t.id, t.title, t.scheduled_datetime, 'topic' as event_type, u.name as creator,
               t.session_start, t.session_end, t.description,
               COUNT(DISTINCT w.id) as participant_count
        FROM topics t
        JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        WHERE t.scheduled_datetime IS NOT NULL
        AND (t.created_by = ? OR EXISTS(SELECT 1 FROM willingness w2 WHERE w2.topic_id = t.id AND w2.user_id = ?))
        GROUP BY t.id
    """, (user['id'], user['id']))
    topic_events = c.fetchall()
    
    # Get custom events
    c.execute("""
        SELECT id, title, event_date, 'event' as event_type, '' as creator,
               '' as session_start, '' as session_end, description, 0 as participant_count
        FROM events
        WHERE user_id = ?
    """, (user['id'],))
    custom_events = c.fetchall()
    
    # Process events
    now = datetime.now()
    upcoming = []
    past = []
    
    for event in topic_events + custom_events:
        raw_date = event[2]
        event_datetime = None
        formatted_date = ''
        
        if raw_date:
            try:
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M', '%Y-%m-%d']:
                    try:
                        event_datetime = datetime.strptime(str(raw_date), fmt)
                        formatted_date = event_datetime.strftime('%b %d, %Y at %I:%M %p')
                        break
                    except ValueError:
                        continue
            except:
                formatted_date = str(raw_date)
        
        # Check if past
        is_past = False
        if event_datetime:
            if event[3] == 'topic' and event[6]:
                try:
                    date_str = event_datetime.strftime('%Y-%m-%d')
                    end_datetime_str = f"{date_str} {event[6]}"
                    end_datetime = datetime.strptime(end_datetime_str, '%Y-%m-%d %H:%M')
                    is_past = now > end_datetime
                except:
                    is_past = now > event_datetime
            else:
                is_past = now > event_datetime
        
        event_data = {
            'id': event[0],
            'title': event[1],
            'date': formatted_date,
            'type': event[3],
            'creator': event[4] if event[4] else '',
            'session_start': event[5] if len(event) > 5 and event[5] else '',
            'session_end': event[6] if len(event) > 6 and event[6] else '',
            'description': event[7] if len(event) > 7 and event[7] else '',
            'participant_count': event[8] if len(event) > 8 else 0,
            'is_past': is_past
        }
        
        if is_past:
            past.append(event_data)
        else:
            upcoming.append(event_data)
    
    conn.close()
    
    return jsonify({
        'upcoming': upcoming,
        'past': past,
        'timestamp': datetime.now().isoformat()
    })


# Helper function for file uploads
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/upload_profile_picture', methods=['POST'])
def upload_profile_picture():
    if 'user' not in session:
        return jsonify({'success': False, 'error': 'Not logged in'}), 401
    
    if 'profile_picture' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400
    
    file = request.files['profile_picture']
    
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        # Create secure filename with user id
        user_id = session['user']['id']
        filename = secure_filename(file.filename)
        ext = filename.rsplit('.', 1)[1].lower()
        new_filename = f"user_{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], new_filename)
        
        # Save file
        file.save(filepath)
        
        # Update database
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        relative_path = f"uploads/profiles/{new_filename}"
        c.execute("UPDATE users SET profile_picture = ? WHERE id = ?", (relative_path, user_id))
        conn.commit()
        
        # Update session
        session['user']['profile_picture'] = relative_path
        
        conn.close()
        
        return jsonify({'success': True, 'profile_picture': relative_path})
    
    return jsonify({'success': False, 'error': 'Invalid file type'}), 400


@app.route('/admin_home')
def admin_home():
    if 'user' not in session or not session['user'].get('is_admin'):
        return redirect(url_for('landing'))
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get all users with their post count
    c.execute("""
        SELECT u.id, u.username, u.profession, u.name, COUNT(t.id) as post_count
        FROM users u
        LEFT JOIN topics t ON u.id = t.created_by
        GROUP BY u.id
        ORDER BY post_count DESC
    """)
    users = c.fetchall()
    
    # Get all topics with creator and participant info
    c.execute("""
        SELECT t.id, t.title, t.duration, t.created_at, t.scheduled_datetime,
               u.name as creator_name,
               COUNT(DISTINCT w.id) as participant_count,
               ROUND(AVG(r.rating), 2) as avg_rating
        FROM topics t
        JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        GROUP BY t.id
        ORDER BY t.created_at DESC
    """)
    all_topics = c.fetchall()
    
    # Get statistics
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM topics")
    total_topics = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM topics WHERE scheduled_datetime IS NOT NULL")
    active_sessions = c.fetchone()[0]
    
    stats = {
        'total_users': total_users,
        'total_topics': total_topics,
        'active_sessions': active_sessions
    }
    
    conn.close()
    
    return render_template('admin_home.html', users=users, all_topics=all_topics, stats=stats)

@app.route('/admin_delete_user/<int:user_id>', methods=['POST'])
def admin_delete_user(user_id):
    if 'user' not in session or not session['user'].get('is_admin'):
        return redirect(url_for('landing'))
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Delete user's willingness entries
    c.execute("DELETE FROM willingness WHERE user_id = ?", (user_id,))
    # Delete user's topics and their willingness
    c.execute("SELECT id FROM topics WHERE created_by = ?", (user_id,))
    topic_ids = [row[0] for row in c.fetchall()]
    
    for topic_id in topic_ids:
        c.execute("DELETE FROM willingness WHERE topic_id = ?", (topic_id,))
    
    # Delete user's topics
    c.execute("DELETE FROM topics WHERE created_by = ?", (user_id,))
    # Delete user
    c.execute("DELETE FROM users WHERE id = ?", (user_id,))
    
    conn.commit()
    conn.close()
    
    return redirect(url_for('admin_home'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Check for admin login
        if username == 'Admin' and password == 'Admin@123':
            session['user'] = {
                'is_admin': True,
                'username': 'Admin'
            }
            return redirect(url_for('admin_home'))

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['user'] = {
                'id': user[0],
                'username': user[1],
                'password': user[2],
                'profession': user[3],
                'name': user[4]
            }
            return redirect(url_for('home'))
        else:
            return "❌ Invalid username or password"

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        profession = request.form['profession']
        name = request.form['name']

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, profession, name) VALUES (?, ?, ?, ?)", (username, password, profession, name))
            conn.commit()
        except sqlite3.IntegrityError:
            return "⚠️ Username already exists"
        finally:
            conn.close()

        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/post_topic', methods=['POST'])
def post_topic():
    if 'user' not in session:
        return redirect(url_for('landing'))

    title = request.form['title']
    description = request.form['description']
    duration = request.form['duration']
    category = request.form.get('category', '').strip()
    user_id = session['user']['id']
    
    # Get current local time
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO topics (title, description, duration, created_by, created_at, category) VALUES (?, ?, ?, ?, ?, ?)", 
              (title, description, duration, user_id, current_time, category))
    conn.commit()
    conn.close()

    return redirect(url_for('home'))

@app.route('/schedule_session/<int:topic_id>', methods=['POST'])
def schedule_session(topic_id):
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    user_id = session['user']['id']
    
    # Get the new separate fields
    scheduled_date = request.form.get('scheduled_date', '').strip()
    session_start = request.form.get('session_start', '').strip()
    session_end = request.form.get('session_end', '').strip()
    
    # Combine date and start time for scheduled_datetime
    if scheduled_date and session_start:
        scheduled_datetime = f"{scheduled_date} {session_start}"
    else:
        return jsonify({'error': 'Date and start time are required'}), 400

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Check if user owns the topic
    c.execute("SELECT created_by FROM topics WHERE id = ?", (topic_id,))
    topic = c.fetchone()
    
    if topic and topic[0] == user_id:
        # Update with scheduled_datetime, session_start, and session_end
        c.execute("""UPDATE topics 
                     SET scheduled_datetime = ?, session_start = ?, session_end = ? 
                     WHERE id = ?""", 
                  (scheduled_datetime, session_start, session_end, topic_id))
        conn.commit()
        conn.close()
        return redirect(url_for('home'))
    
    conn.close()
    return jsonify({'error': 'Unauthorized'}), 403


@app.route('/rate_topic/<int:topic_id>', methods=['POST'])
def rate_topic(topic_id):
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    user_id = session['user']['id']
    try:
        rating = float(request.form.get('rating', '0'))
    except ValueError:
        return jsonify({'error': 'Invalid rating'}), 400

    if rating < 0 or rating > 5:
        return jsonify({'error': 'Rating out of range'}), 400

    feedback = request.form.get('feedback', '').strip()
    
    # Get current local time
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Check if topic has a scheduled date and if it has passed
    c.execute("SELECT scheduled_datetime FROM topics WHERE id = ?", (topic_id,))
    topic = c.fetchone()
    
    if topic and topic[0]:
        # Topic has a scheduled date, check if it has passed
        try:
            # Try different formats for scheduled_datetime
            scheduled_str = str(topic[0])
            scheduled_dt = None
            for fmt in ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d']:
                try:
                    scheduled_dt = datetime.strptime(scheduled_str, fmt)
                    break
                except ValueError:
                    continue
            
            if scheduled_dt:
                now = datetime.now()
                if now < scheduled_dt:
                    conn.close()
                    return jsonify({'error': 'Feedback can only be submitted after the scheduled session date'}), 400
        except Exception:
            # If parsing fails, allow rating (backward compatibility)
            pass
    
    try:
        # Check if rating already exists
        c.execute("SELECT id FROM ratings WHERE user_id = ? AND topic_id = ?", (user_id, topic_id))
        existing = c.fetchone()
        
        if existing:
            # Update existing rating
            if feedback:
                c.execute("UPDATE ratings SET rating = ?, feedback = ?, updated_at = ? WHERE user_id = ? AND topic_id = ?",
                          (rating, feedback, current_time, user_id, topic_id))
            else:
                c.execute("UPDATE ratings SET rating = ?, updated_at = ? WHERE user_id = ? AND topic_id = ?",
                          (rating, current_time, user_id, topic_id))
        else:
            # Insert new rating with current local time
            c.execute("INSERT INTO ratings (user_id, topic_id, rating, feedback, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                      (user_id, topic_id, rating, feedback, current_time, current_time))
        
        # Return fresh aggregates
        c.execute("SELECT ROUND(AVG(rating), 2), COUNT(1) FROM ratings WHERE topic_id = ?", (topic_id,))
        avg_rating, count = c.fetchone()
        conn.commit()
        conn.close()
        return jsonify({'ok': True, 'avg': avg_rating or 0.0, 'count': count})
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/delete_topic/<int:topic_id>', methods=['GET'])
def delete_topic(topic_id):
    if 'user' not in session:
        return redirect(url_for('landing'))

    user_id = session['user']['id']

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Check if user owns the topic
    c.execute("SELECT created_by FROM topics WHERE id = ?", (topic_id,))
    topic = c.fetchone()
    
    if topic and topic[0] == user_id:
        # Delete willingness entries first
        c.execute("DELETE FROM willingness WHERE topic_id = ?", (topic_id,))
        # Delete the topic
        c.execute("DELETE FROM topics WHERE id = ?", (topic_id,))
        conn.commit()
    
    conn.close()
    return redirect(url_for('home'))

@app.route('/willing_to_join/<int:topic_id>', methods=['POST'])
def willing_to_join(topic_id):
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    user_id = session['user']['id']

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    try:
        # Check if user owns the topic
        c.execute("SELECT created_by FROM topics WHERE id = ?", (topic_id,))
        topic = c.fetchone()
        
        if topic and topic[0] == user_id:
            return jsonify({'error': 'Cannot join your own topic'}), 403
        
        # Check if already willing
        c.execute("SELECT id FROM willingness WHERE user_id = ? AND topic_id = ?", (user_id, topic_id))
        existing = c.fetchone()
        
        if existing:
            # Remove willingness
            c.execute("DELETE FROM willingness WHERE user_id = ? AND topic_id = ?", (user_id, topic_id))
            action = 'removed'
        else:
            # Add willingness
            c.execute("INSERT INTO willingness (user_id, topic_id) VALUES (?, ?)", (user_id, topic_id))
            action = 'added'
        
        # Get updated count
        c.execute("SELECT COUNT(*) FROM willingness WHERE topic_id = ?", (topic_id,))
        count = c.fetchone()[0]
        
        conn.commit()
        conn.close()
        return jsonify({'action': action, 'count': count})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

# --- Calendar Event Routes ---
@app.route('/create_event', methods=['POST'])
def create_event():
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user']['id']
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    event_date = request.form.get('event_date', '').strip()
    
    if not title or not event_date:
        return jsonify({'error': 'Title and date are required'}), 400
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    try:
        c.execute("INSERT INTO events (user_id, title, description, event_date) VALUES (?, ?, ?, ?)",
                  (user_id, title, description, event_date))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/delete_event/<int:event_id>', methods=['POST'])
def delete_event(event_id):
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user']['id']
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Check if user owns the event
    c.execute("SELECT user_id FROM events WHERE id = ?", (event_id,))
    event = c.fetchone()
    
    if event and event[0] == user_id:
        c.execute("DELETE FROM events WHERE id = ?", (event_id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    
    conn.close()
    return jsonify({'error': 'Unauthorized'}), 403

# --- Leave Class Route ---
@app.route('/leave_class/<int:topic_id>', methods=['POST'])
def leave_class(topic_id):
    if 'user' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user']['id']
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    try:
        c.execute("DELETE FROM willingness WHERE user_id = ? AND topic_id = ?", (user_id, topic_id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

# --- Profile Management Routes ---
@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'user' not in session:
        return redirect(url_for('landing'))
    
    user_id = session['user']['id']
    name = request.form.get('name', '').strip()
    profession = request.form.get('profession', '').strip()
    bio = request.form.get('bio', '').strip()
    old_password = request.form.get('old_password', '').strip()
    new_password = request.form.get('new_password', '').strip()
    confirm_password = request.form.get('confirm_password', '').strip()
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    try:
        # Update name, profession, and bio if provided
        if name and profession:
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            c.execute("UPDATE users SET name = ?, profession = ?, bio = ?, last_active = ? WHERE id = ?", 
                      (name, profession, bio, current_time, user_id))
            # Update session
            session['user']['name'] = name
            session['user']['profession'] = profession
            session['user']['bio'] = bio
        
        # Update password if all password fields are provided
        if old_password and new_password and confirm_password:
            # Verify old password
            c.execute("SELECT password FROM users WHERE id = ?", (user_id,))
            user = c.fetchone()
            
            if user and user[0] == old_password:
                if new_password == confirm_password:
                    c.execute("UPDATE users SET password = ? WHERE id = ?", 
                              (new_password, user_id))
                    session['user']['password'] = new_password
                else:
                    conn.close()
                    return jsonify({'error': 'New passwords do not match'}), 400
            else:
                conn.close()
                return jsonify({'error': 'Incorrect old password'}), 400
        
        conn.commit()
        conn.close()
        return redirect(url_for('profile_page'))
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

# --- Enhanced Admin Routes ---
@app.route('/admin_view_topic/<int:topic_id>')
def admin_view_topic(topic_id):
    if 'user' not in session or not session['user'].get('is_admin'):
        return redirect(url_for('landing'))
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get topic details
    c.execute("""
        SELECT t.id, t.title, t.description, t.duration, t.created_at, t.scheduled_datetime,
               u.name as creator_name, u.username as creator_username
        FROM topics t
        JOIN users u ON t.created_by = u.id
        WHERE t.id = ?
    """, (topic_id,))
    topic = c.fetchone()
    
    # Get participants
    c.execute("""
        SELECT u.name, u.username, u.profession
        FROM willingness w
        JOIN users u ON w.user_id = u.id
        WHERE w.topic_id = ?
    """, (topic_id,))
    participants = c.fetchall()
    
    conn.close()
    
    if topic:
        return jsonify({
            'topic': {
                'id': topic[0],
                'title': topic[1],
                'description': topic[2],
                'duration': topic[3],
                'creator': topic[6]
            },
            'participants': [{'name': p[0], 'username': p[1], 'profession': p[2]} for p in participants]
        })
    else:
        return jsonify({'error': 'Topic not found'}), 404

@app.route('/admin_delete_topic/<int:topic_id>', methods=['POST'])
def admin_delete_topic(topic_id):
    if 'user' not in session or not session['user'].get('is_admin'):
        return redirect(url_for('landing'))
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Delete willingness entries first
    c.execute("DELETE FROM willingness WHERE topic_id = ?", (topic_id,))
    # Delete ratings
    c.execute("DELETE FROM ratings WHERE topic_id = ?", (topic_id,))
    # Delete the topic
    c.execute("DELETE FROM topics WHERE id = ?", (topic_id,))
    
    conn.commit()
    conn.close()
    
    return redirect(url_for('admin_home'))

# --- Video Session Management Routes ---

@app.route('/api/session/create/<int:topic_id>', methods=['POST'])
def create_session(topic_id):
    """Create a new video session for a topic"""
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user = session['user']
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Verify topic exists and user has access
    c.execute("SELECT created_by FROM topics WHERE id = ?", (topic_id,))
    topic = c.fetchone()
    if not topic:
        conn.close()
        return jsonify({'error': 'Topic not found'}), 404
    
    # Check if session already exists for this topic
    c.execute("SELECT id, room_id FROM sessions WHERE topic_id = ? AND is_active = 1", (topic_id,))
    existing_session = c.fetchone()
    if existing_session:
        conn.close()
        return jsonify({
            'session_id': existing_session[0],
            'room_id': existing_session[1]
        })
    
    # Create new session with unique room_id
    import uuid
    room_id = str(uuid.uuid4())
    c.execute("""
        INSERT INTO sessions (topic_id, room_id, is_active)
        VALUES (?, ?, 1)
    """, (topic_id, room_id))
    session_id = c.lastrowid
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'session_id': session_id,
        'room_id': room_id
    })

@app.route('/api/session/join/<int:session_id>', methods=['POST'])
def join_session_api(session_id):
    """Join an existing video session"""
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user = session['user']
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get session details
    c.execute("""
        SELECT s.id, s.topic_id, s.room_id, s.is_active, t.title
        FROM sessions s
        JOIN topics t ON s.topic_id = t.id
        WHERE s.id = ?
    """, (session_id,))
    session_data = c.fetchone()
    
    if not session_data:
        conn.close()
        return jsonify({'error': 'Session not found'}), 404
    
    if not session_data[3]:  # is_active
        conn.close()
        return jsonify({'error': 'Session has ended'}), 400
    
    # Record participant join
    c.execute("""
        INSERT INTO session_participants (session_id, user_id)
        VALUES (?, ?)
    """, (session_id, user['id']))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'room_id': session_data[2],
        'topic_title': session_data[4]
    })

@app.route('/api/session/<int:session_id>', methods=['GET'])
def get_session(session_id):
    """Get session details"""
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    c.execute("""
        SELECT s.id, s.topic_id, s.room_id, s.is_active, t.title, s.created_at
        FROM sessions s
        JOIN topics t ON s.topic_id = t.id
        WHERE s.id = ?
    """, (session_id,))
    session_data = c.fetchone()
    
    if not session_data:
        conn.close()
        return jsonify({'error': 'Session not found'}), 404
    
    # Get participants
    c.execute("""
        SELECT u.id, u.name, u.username, sp.joined_at
        FROM session_participants sp
        JOIN users u ON sp.user_id = u.id
        WHERE sp.session_id = ? AND sp.left_at IS NULL
        ORDER BY sp.joined_at ASC
    """, (session_id,))
    participants = [{'id': p[0], 'name': p[1], 'username': p[2], 'joined_at': p[3]} for p in c.fetchall()]
    
    conn.close()
    
    return jsonify({
        'id': session_data[0],
        'topic_id': session_data[1],
        'room_id': session_data[2],
        'is_active': bool(session_data[3]),
        'topic_title': session_data[4],
        'created_at': session_data[5],
        'participants': participants
    })

@app.route('/api/session/<int:session_id>/end', methods=['POST'])
def end_session(session_id):
    """End a video session"""
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Update session
    c.execute("""
        UPDATE sessions
        SET is_active = 0, ended_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (session_id,))
    
    # Update all participants' left_at
    c.execute("""
        UPDATE session_participants
        SET left_at = CURRENT_TIMESTAMP
        WHERE session_id = ? AND left_at IS NULL
    """, (session_id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/session/<int:topic_id>')
def session_room(topic_id):
    """Render the video session room page"""
    if 'user' not in session:
        return redirect(url_for('landing'))
    
    user = session['user']
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get topic details
    c.execute("""
        SELECT t.id, t.title, t.description, t.duration, u.name
        FROM topics t
        JOIN users u ON t.created_by = u.id
        WHERE t.id = ?
    """, (topic_id,))
    topic = c.fetchone()
    
    if not topic:
        conn.close()
        return "Topic not found", 404
    
    # Get or create session
    c.execute("SELECT id, room_id FROM sessions WHERE topic_id = ? AND is_active = 1", (topic_id,))
    session_data = c.fetchone()
    
    if not session_data:
        # Create new session
        import uuid
        room_id = str(uuid.uuid4())
        c.execute("""
            INSERT INTO sessions (topic_id, room_id, is_active)
            VALUES (?, ?, 1)
        """, (topic_id, room_id))
        session_id = c.lastrowid
        conn.commit()
    else:
        session_id = session_data[0]
        room_id = session_data[1]
    
    conn.close()
    
    return render_template('session_room.html', 
                         topic={
                             'id': topic[0],
                             'title': topic[1],
                             'description': topic[2],
                             'duration': topic[3],
                             'instructor': topic[4]
                         },
                         session_id=session_id,
                         room_id=room_id,
                         user=user)

# --- Socket.IO Event Handlers ---

@socketio.on('join-room')
def handle_join_room(data):
    """Handle user joining a room"""
    room_id = data.get('roomId')
    user_id = data.get('userId')
    username = data.get('username')
    
    join_room(room_id)
    emit('user-joined', {
        'userId': user_id,
        'username': username
    }, room=room_id, skip_sid=request.sid)

@socketio.on('offer')
def handle_offer(data):
    """Handle WebRTC offer"""
    room_id = data.get('roomId')
    offer = data.get('offer')
    from_user = data.get('fromUser')
    to_user = data.get('toUser')
    
    emit('offer', {
        'offer': offer,
        'fromUser': from_user
    }, room=room_id, skip_sid=request.sid)

@socketio.on('answer')
def handle_answer(data):
    """Handle WebRTC answer"""
    room_id = data.get('roomId')
    answer = data.get('answer')
    from_user = data.get('fromUser')
    to_user = data.get('toUser')
    
    emit('answer', {
        'answer': answer,
        'fromUser': from_user
    }, room=room_id, skip_sid=request.sid)

@socketio.on('ice-candidate')
def handle_ice_candidate(data):
    """Handle ICE candidate exchange"""
    room_id = data.get('roomId')
    candidate = data.get('candidate')
    from_user = data.get('fromUser')
    
    emit('ice-candidate', {
        'candidate': candidate,
        'fromUser': from_user
    }, room=room_id, skip_sid=request.sid)

@socketio.on('chat-message')
def handle_chat_message(data):
    """Handle chat messages"""
    room_id = data.get('roomId')
    session_id = data.get('sessionId')
    user_id = data.get('userId')
    username = data.get('username')
    message = data.get('message')
    
    # Save to database
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO chat_messages (session_id, user_id, message)
        VALUES (?, ?, ?)
    """, (session_id, user_id, message))
    conn.commit()
    conn.close()
    
    # Broadcast to room
    emit('chat-message', {
        'userId': user_id,
        'username': username,
        'message': message,
        'timestamp': datetime.now().strftime('%I:%M %p')
    }, room=room_id)

@socketio.on('whiteboard-update')
def handle_whiteboard_update(data):
    """Handle whiteboard updates"""
    room_id = data.get('roomId')
    canvas_data = data.get('canvasData')
    
    # Broadcast to other users
    emit('whiteboard-update', {
        'canvasData': canvas_data
    }, room=room_id, skip_sid=request.sid)

@socketio.on('screen-share-start')
def handle_screen_share_start(data):
    """Handle screen sharing started"""
    room_id = data.get('roomId')
    user_id = data.get('userId')
    username = data.get('username')
    
    emit('screen-share-start', {
        'userId': user_id,
        'username': username
    }, room=room_id, skip_sid=request.sid)

@socketio.on('screen-share-stop')
def handle_screen_share_stop(data):
    """Handle screen sharing stopped"""
    room_id = data.get('roomId')
    user_id = data.get('userId')
    
    emit('screen-share-stop', {
        'userId': user_id
    }, room=room_id, skip_sid=request.sid)

@socketio.on('leave-room')
def handle_leave_room(data):
    """Handle user leaving room"""
    room_id = data.get('roomId')
    user_id = data.get('userId')
    username = data.get('username')
    session_id = data.get('sessionId')
    
    # Update participant left_at time
    if session_id:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("""
            UPDATE session_participants
            SET left_at = CURRENT_TIMESTAMP
            WHERE session_id = ? AND user_id = ? AND left_at IS NULL
        """, (session_id, user_id))
        conn.commit()
        conn.close()
    
    leave_room(room_id)
    emit('user-left', {
        'userId': user_id,
        'username': username
    }, room=room_id)



@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('landing'))


if __name__ == '__main__':
    init_db()
    
    # Get network IP address for mobile access
    def get_local_ip():
        try:
            # Create a socket to determine the local network IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # Connect to a public DNS server (doesn't actually send data)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            return local_ip
        except Exception:
            return "Unable to detect"
    
    # Generate SSL certificates for HTTPS (required for mobile camera access)
    def setup_ssl():
        """Setup SSL certificates for HTTPS"""
        try:
            from generate_cert import generate_self_signed_cert
            cert_file, key_file = generate_self_signed_cert()
            if cert_file and key_file:
                return (cert_file, key_file)
        except Exception as e:
            print(f"⚠️  Could not generate SSL certificate: {e}")
        return None
    
    network_ip = get_local_ip()
    port = 5000
    
    # Setup SSL for HTTPS (required for camera on mobile)
    ssl_context = setup_ssl()
    
    print("\n" + "="*70)
    print("🚀 StudyMate Server Starting...")
    print("="*70)
    
    if ssl_context:
        print(f"📍 Local (HTTP):       http://localhost:{port}")
        print(f"🔒 Local (HTTPS):      https://localhost:{port}")
        print(f"📱 Mobile (HTTPS):     https://{network_ip}:{port}")
        print("="*70)
        print("💡 For CAMERA ACCESS on mobile:")
        print(f"   1. Connect phone to same WiFi")
        print(f"   2. Go to: https://{network_ip}:{port}")
        print(f"   3. Click 'Advanced' → 'Proceed anyway' (accept certificate)")
        print(f"   4. Camera should now work! 📸")
    else:
        print(f"📍 Local (HTTP):       http://localhost:{port}")
        print(f"📱 Mobile (HTTP):      http://{network_ip}:{port}")
        print("="*70)
        print("⚠️  HTTPS not available - camera won't work on mobile")
        print("   Install pyOpenSSL: pip install pyOpenSSL")
    
    print("="*70 + "\n")
    
    # Run with SSL if available
    if ssl_context:
        socketio.run(app, host='0.0.0.0', port=port, debug=True, ssl_context=ssl_context)
    else:
        socketio.run(app, host='0.0.0.0', port=port, debug=True)