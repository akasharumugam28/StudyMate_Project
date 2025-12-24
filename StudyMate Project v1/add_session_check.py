import re
from datetime import datetime

# Read the file
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the home function and update the logic for filtering topics
# We need to add logic to check if session has ended (compare current time with scheduled_datetime + session_end)

# First, let's update the Available Topics filtering logic in the home() function
# Find the section where topics are processed and add time-based filtering

# Add helper function to check if session has ended
helper_function = '''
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

'''

# Insert the helper function before the home route
insertion_point = "@app.route('/home')"
if insertion_point in content:
    content = content.replace(insertion_point, helper_function + insertion_point)

# Write back
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully added session end checking helper function!")
