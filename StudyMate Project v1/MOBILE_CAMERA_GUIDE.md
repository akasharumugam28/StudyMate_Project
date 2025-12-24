# 📸 Mobile Camera Access Guide

## ✅ HTTPS is Now Enabled!

Your StudyMate server now supports **HTTPS** which is required for camera access on mobile phones.

---

## 🚀 Quick Start

### 1. Start the Server

```bash
cd "c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1"
python main.py
```

You'll see output like:
```
======================================================================
🚀 StudyMate Server Starting...
======================================================================
🔐 Generating self-signed SSL certificate...
✅ Certificate generated: ssl\cert.pem
✅ Private key generated: ssl\key.pem
📍 Local (HTTP):       http://localhost:5000
🔒 Local (HTTPS):      https://localhost:5000
📱 Mobile (HTTPS):     https://192.168.43.31:5000
======================================================================
💡 For CAMERA ACCESS on mobile:
   1. Connect phone to same WiFi
   2. Go to: https://192.168.43.31:5000
   3. Click 'Advanced' → 'Proceed anyway' (accept certificate)
   4. Camera should now work! 📸
======================================================================
```

---

## 📱 Accessing from Your Mobile Phone

### Step 1: Connect to Same WiFi
- Make sure your phone and computer are on the **same WiFi network**

### Step 2: Open HTTPS URL on Your Phone
- Copy the **Mobile (HTTPS)** URL from the server output
- Example: `https://192.168.43.31:5000`
- Open it in your phone's browser (Chrome, Safari, etc.)

### Step 3: Accept Security Certificate
Since this is a self-signed certificate, you'll see a security warning:

**On iPhone (Safari):**
1. You'll see "This Connection Is Not Private"
2. Tap "Show Details"
3. Tap "visit this website"
4. Tap "Visit Website" again

**On Android (Chrome):**
1. You'll see "Your connection is not private"
2. Tap "Advanced"
3. Tap "Proceed to 192.168.43.31 (unsafe)"

**Note:** This is completely safe for local development! The warning appears because the certificate is self-signed.

### Step 4: Allow Camera Access
1. Login to your account
2. Join or create a session
3. When prompted, tap **"Allow"** for camera and microphone access
4. Your camera should now work! 📸

---

## 🎥 Testing Camera

Once you've completed the steps above:

1. **Create a test session** or join an existing one
2. You should see your **video feed** appear
3. Try the camera controls:
   - 📷 Toggle camera on/off
   - 🎤 Toggle microphone on/off
   - 🖥️ Share screen (if supported)

---

## 🔧 Troubleshooting

### Camera still not working?

**Check HTTPS:**
- Make sure you're using `https://` not `http://`
- The URL should start with 🔒

**Check Permissions:**
- Go to your phone's Settings → Browser → Permissions
- Make sure Camera and Microphone are allowed for the site

**Check WiFi:**
- Both devices must be on the same network
- Try the IP address shown in the server output

**Clear Browser Data:**
- Sometimes clearing browser cache helps
- Settings → Privacy → Clear Browsing Data

### Security Warning Won't Go Away?

This is normal! Self-signed certificates always show warnings. Just:
1. Click "Advanced" or "Details"
2. Click "Proceed anyway" or "Visit this website"
3. The warning is safe to ignore for local development

### Different IP Address?

The IP address (e.g., `192.168.43.31`) can change:
- When you reconnect to WiFi
- When you restart your router
- When DHCP lease expires

**Solution:** Always check the IP shown in the server startup message!

---

##  Production Deployment (No Warnings!)

For production use without certificate warnings, deploy to:

**Railway.app or Render.com** (both provide free HTTPS):
```bash
# See DEPLOYMENT.md for full instructions
git push origin main
# Then deploy via Railway or Render dashboard
```

Production URLs (e.g., `https://studymate.railway.app`) will have:
- ✅ Valid SSL certificate (no warnings!)
- ✅ Access from anywhere (not just local WiFi)
- ✅ Professional setup

---

## 📚 Summary

| Setup | URL Type | Camera on Mobile | Certificate Warning |
|-------|----------|------------------|---------------------|
| **HTTP (old)** | `http://IP:5000` | ❌ Doesn't work | No warning |
| **HTTPS (new)** | `https://IP:5000` | ✅ Works! | ⚠️ Yes (safe to ignore) |
| **Production** | `https://app.com` | ✅ Works! | ✅ No warning |

---

## 🎯 You're All Set!

Your camera should now work perfectly on mobile devices. Enjoy your StudyMate video sessions! 🎉

**Questions?** Check the troubleshooting section above or see `DEPLOYMENT.md` for production deployment.
