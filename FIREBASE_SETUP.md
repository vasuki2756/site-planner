# Firebase Authentication Setup Guide

## Overview
Your application now supports **Firebase Authentication** for secure, cloud-managed user authentication.

## Step 1: Get Firebase Service Account Key

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project: **agentic-planner**
3. Click **Settings** (⚙️) → **Service Accounts** tab
4. Click **Generate New Private Key** button
5. Save the JSON file as `firebase-key.json` in the backend directory:
   ```
   backend/site_micro_planner_backend/firebase-key.json
   ```

## Step 2: Set Environment Variables

### Win powershell:
```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS = "C:\Users\mvmak\Downloads\mini-project\backend\site_micro_planner_backend\firebase-key.json"
```

### Or add to `.env` file (backend):
```
GOOGLE_APPLICATION_CREDENTIALS=./firebase-key.json
```

## Step 3: Install Backend Dependencies

```bash
pip install firebase-admin
```

Or install all requirements:
```bash
pip install -r requirements.txt
```

## Step 4: Verify Frontend Configuration

Frontend already has Firebase configured in `.env.local`:
```
VITE_FIREBASE_API_KEY=AIzaSyALYDZJuDfo_P28xfEh8n0xMo7GCjI0X3Q
VITE_FIREBASE_AUTH_DOMAIN=agentic-planner.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=agentic-planner
```

## Step 5: Restart Backend Server

```bash
cd backend/site_micro_planner_backend
uvicorn app.main:app --reload
```

## How It Works

### Frontend (Firebase SDK)
1. User registers/logs in with email + password
2. Firebase SDK handles authentication
3. Firebase returns an ID token
4. Token sent to backend with each API request

### Backend (Firebase Admin SDK)
1. Receives Firebase ID token from frontend
2. Verifies token using Firebase Admin SDK
3. Syncs user to backend user store
4. Returns user data in response

## Testing

### 1. Test Registration/Login
- Open http://localhost:5173
- Click Register
- Enter email and password
- Firebase handles authentication

### 2. Test Backend Connection
```bash
# Check if backend can verify Firebase tokens
curl -H "Authorization: Bearer YOUR_FIREBASE_TOKEN" http://localhost:8000/api/plans/
```

## Security Features

✅ **Firebase Managed Security**
- Automatic password hashing
- Email verification (optional)
- Account recovery options
- Multi-factor authentication (optional)

✅ **Backend Verification**
- All tokens verified server-side
- Firebase Admin SDK validation
- User sync to backend database

✅ **Token Management**
- Automatic token refresh (24 hours)
- Secure storage in browser
- Automatic logout on expiry

## User Data Flow

```
Firebase Auth
     ↓
ID Token → Backend
     ↓
Token Verification (Firebase Admin SDK)
     ↓
Sync to Backend Database
     ↓
Create/Update User Record
     ↓
Grant API Access
```

## Troubleshooting

### Issue: "Firebase not initialized"
- Make sure `firebase-key.json` is in the backend directory
- Check `GOOGLE_APPLICATION_CREDENTIALS` environment variable

### Issue: "Invalid Firebase token"
- Ensure frontend is using correct Firebase project ID
- Token might be expired (refresh and retry)
- Check backend logs for detailed error

### Issue: "User not found after Firebase login"
- Backend automatically syncs users on first login
- Check backend `users` table
- Verify `/api/auth/firebase-sync` endpoint is working

## Next Steps

1. ✅ Install `firebase-admin` package
2. ✅ Add `firebase-key.json` to backend
3. ✅ Set `GOOGLE_APPLICATION_CREDENTIALS` environment variable
4. ✅ Restart backend server
5. ✅ Test registration/login flow
6. ✅ Verify users sync to backend database
