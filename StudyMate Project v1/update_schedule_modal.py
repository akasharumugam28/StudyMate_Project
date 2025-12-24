import re

# Read the file
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\templates\home.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the schedule modal form fields
old_form = '''                <div class="form-group">
                    <label>Select Date & Time:</label>
                    <input type="datetime-local" name="scheduled_datetime" id="scheduled_datetime" required>
                    <input type="hidden" name="topic_id" id="topic_id">
                </div>'''

new_form = '''                <div class="form-group">
                    <label>Select Date:</label>
                    <input type="date" name="scheduled_date" id="scheduled_date" required>
                </div>
                <div class="form-group">
                    <label>Start Time:</label>
                    <input type="time" name="session_start" id="session_start" required>
                </div>
                <div class="form-group">
                    <label>End Time:</label>
                    <input type="time" name="session_end" id="session_end" required>
                    <input type="hidden" name="topic_id" id="topic_id">
                </div>'''

# Replace
content = content.replace(old_form, new_form)

# Also update the JavaScript function
old_js = '''        function openScheduleModal(button) {
            const topicId = button.getAttribute('data-topic-id');

            const modal = document.getElementById('scheduleModal');
            const form = document.getElementById('scheduleForm');
            const datetimeInput = document.getElementById('scheduled_datetime');
            const topicIdInput = document.getElementById('topic_id');

            // Allow current time and date (no minimum date constraint)
            // Set form action
            form.action = `/schedule_session/${topicId}`;
            topicIdInput.value = topicId;

            // Set to current time by default (allows current and past dates)
            const now = new Date();
            datetimeInput.value = now.toISOString().slice(0, 16);
            datetimeInput.removeAttribute('min'); // Remove any minimum date constraint

            modal.style.display = 'flex';
        }'''

new_js = '''        function openScheduleModal(button) {
            const topicId = button.getAttribute('data-topic-id');

            const modal = document.getElementById('scheduleModal');
            const form = document.getElementById('scheduleForm');
            const dateInput = document.getElementById('scheduled_date');
            const startTimeInput = document.getElementById('session_start');
            const endTimeInput = document.getElementById('session_end');
            const topicIdInput = document.getElementById('topic_id');

            // Set form action
            form.action = `/schedule_session/${topicId}`;
            topicIdInput.value = topicId;

            // Set to current date by default
            const now = new Date();
            const todayStr = now.toISOString().split('T')[0];
            dateInput.value = todayStr;
            dateInput.removeAttribute('min'); // Allow current and past dates
            
            // Set default times
            startTimeInput.value = '09:00';
            endTimeInput.value = '10:00';

            modal.style.display = 'flex';
        }'''

# Replace
content = content.replace(old_js, new_js)

# Write back
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\templates\home.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated home.html with start and end time fields!")
