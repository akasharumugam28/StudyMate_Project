import re

# Read the file
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Update completed_topics query (search for the pattern more broadly)
# Find and replace the SELECT for completed topics
old_completed = '''    # Get completed topics (topics that user has rated and the class date has passed)
    c.execute("""
        SELECT DISTINCT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               u.username, u.name,
               r.rating, r.feedback, r.created_at,
               ROUND(AVG(all_r.rating), 2) as avg_rating,
               COUNT(all_r.id) as ratings_count
        FROM topics t
        JOIN ratings r ON t.id = r.topic_id
        JOIN users u ON t.created_by = u.id
        LEFT JOIN ratings all_r ON t.id = all_r.topic_id
        WHERE r.user_id = ?
        GROUP BY t.id, r.id
        ORDER BY r.created_at DESC
    """, (user['id'],))'''

new_completed = '''    # Get completed topics (topics that user has rated and the class date has passed)
    c.execute("""
        SELECT DISTINCT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               u.username, u.name,
               r.rating, r.feedback, r.created_at,
               ROUND(AVG(all_r.rating), 2) as avg_rating,
               COUNT(all_r.id) as ratings_count,
               t.session_start, t.session_end
        FROM topics t
        JOIN ratings r ON t.id = r.topic_id
        JOIN users u ON t.created_by = u.id
        LEFT JOIN ratings all_r ON t.id = all_r.topic_id
        WHERE r.user_id = ?
        GROUP BY t.id, r.id
        ORDER BY r.created_at DESC
    """, (user['id'],))'''

content = content.replace(old_completed, new_completed)

# Update joined_classes query
old_joined = '''    # Get joined classes (topics user expressed willingness to join)
    c.execute("""
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               u.username, u.name,
               COUNT(DISTINCT w.id) as participants_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating
        FROM topics t
        JOIN willingness w_user ON t.id = w_user.topic_id
        JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        WHERE w_user.user_id = ? AND t.created_by != ?
        GROUP BY t.id
        ORDER BY t.created_at DESC
    """, (user['id'], user['id']))'''

new_joined = '''    # Get joined classes (topics user expressed willingness to join)
    c.execute("""
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               u.username, u.name,
               COUNT(DISTINCT w.id) as participants_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               t.session_start, t.session_end
        FROM topics t
        JOIN willingness w_user ON t.id = w_user.topic_id
        JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        WHERE w_user.user_id = ? AND t.created_by != ?
        GROUP BY t.id
        ORDER BY t.created_at DESC
    """, (user['id'], user['id']))'''

content = content.replace(old_joined, new_joined)

# Write back
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated completed_topics and joined_classes queries!")
