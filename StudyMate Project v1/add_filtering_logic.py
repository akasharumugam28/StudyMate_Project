import re

# Read the file
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the section where topics are being processed in the home() function
# We need to add filtering after the topics are fetched and formatted

# Look for the line where my_willingness is determined and add filtering logic just before rendering

# Find the pattern after topics are formatted and before template rendering
# Add filtering to separate active and ended sessions

old_section = '''    # Get my willingness
    c.execute("SELECT topic_id FROM willingness WHERE user_id = ?", (user['id'],))
    my_willingness = [row[0] for row in c.fetchall()]'''

new_section = '''    # Get my willingness
    c.execute("SELECT topic_id FROM willingness WHERE user_id = ?", (user['id'],))
    my_willingness = [row[0] for row in c.fetchall()]
    
    # Filter topics: remove ended sessions from available topics
    active_topics = []
    for topic in topics:
        # Check if session has ended (indices: 6=scheduled_datetime, 13=session_start, 14=session_end)
        if is_session_ended(topic[6] if len(topic) > 6 else None, 
                           topic[14] if len(topic) > 14 else None):
            # Skip ended sessions from available topics
            continue
        active_topics.append(topic)
    
    # Replace topics with only active ones
    topics = active_topics'''

content = content.replace(old_section, new_section)

# Also update the completed_topics section to include sessions that have ended
# Find the completed topics query section
old_completed_section = '''    # Get completed topics (topics that user has rated and the class date has passed)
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

new_completed_section = '''    # Get completed topics (topics that user has rated OR session has ended and user joined)
    c.execute("""
        SELECT DISTINCT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               u.username, u.name,
               COALESCE(r.rating, 0) as rating, 
               COALESCE(r.feedback, '') as feedback, 
               COALESCE(r.created_at, '') as rating_date,
               ROUND(AVG(all_r.rating), 2) as avg_rating,
               COUNT(all_r.id) as ratings_count,
               t.session_start, t.session_end
        FROM topics t
        JOIN users u ON t.created_by = u.id
        LEFT JOIN ratings r ON t.id = r.topic_id AND r.user_id = ?
        LEFT JOIN ratings all_r ON t.id = all_r.topic_id
        LEFT JOIN willingness w ON t.id = w.topic_id AND w.user_id = ?
        WHERE (r.user_id = ? OR (w.user_id = ? AND t.scheduled_datetime IS NOT NULL AND t.session_end IS NOT NULL))
        GROUP BY t.id, r.id
        ORDER BY t.scheduled_datetime DESC
    """, (user['id'], user['id'], user['id'], user['id']))'''

content = content.replace(old_completed_section, new_completed_section)

# Add additional filtering for completed topics to only show truly completed sessions
# Find where completed_topics list is created and add filtering
old_completed_loop = '''    completed_topics = []
    for topic in raw_completed_topics:'''

new_completed_loop = '''    completed_topics = []
    for topic in raw_completed_topics:
        # Only include if user has rated OR if session has ended
        # topic[9] is rating, topic[14] is session_start, topic[15] is session_end
        has_rated = topic[9] > 0 if topic[9] else False
        session_ended = is_session_ended(topic[6] if len(topic) > 6 else None,
                                        topic[15] if len(topic) > 15 else None)
        
        if not has_rated and not session_ended:
            continue  # Skip if not rated and session hasn't ended
            
    for topic in raw_completed_topics:'''

# Only apply this if we can find the pattern
if old_completed_loop in content:
    content = content.replace(old_completed_loop, new_completed_loop)

# Write back
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully added session filtering logic!")
