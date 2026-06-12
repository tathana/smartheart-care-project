# ❤️ SmartHeart Care App

SmartHeart Care is a mobile ECG monitoring application built with **Flutter**, designed using an **Offline-First Architecture** with automatic cloud synchronization.

The system records ECG (Lead I) signals from a BLE device, segments them into structured time windows, stores data locally using **SQLite**, and synchronizes securely to **Firebase Firestore** when internet connectivity becomes available.

---

## 🚀 Project Overview

SmartHeart Care enables users to:

- **Record ECG (Lead I)** signals via BLE device
- **Persist ECG sessions locally** (offline support)
- **Segment ECG signals** into strict 10-second windows (sample-based)
- **Manage a 1:1 Health Note** per session
- **Automatically synchronize data** to cloud when online
- **View session history** and detailed signal playback
- **Export session data** in JSON format

This project was developed as a **Computer Engineering & AI Capstone Project**, focusing on:
- Robust system architecture
- Medical data integrity
- Edge-to-cloud synchronization
- AI-ready ECG data structuring

---

## 🏗 System Architecture

The application follows an **Offline-First Design Pattern** with three logical layers:

### 1️⃣ Local Layer
- **SQLite database** for sessions and health notes
- **Raw ECG samples** stored on-device
- **Explicit sync state tracking**:
  - `pending`
  - `syncing`
  - `synced`
  - `error`

### 2️⃣ Sync Layer
- **Dedicated SyncService**
- **Automatic synchronization** triggered by network availability
- **Strict data integrity verification**
- **Non-destructive sync status updates**
- **Window-based segmentation** (10s fixed windows)

### 3️⃣ Cloud Layer
- **Firebase Firestore**
- **Structured document hierarchy**:
  ```
  users/{uid}/sessions/{sessionId}
      ├── metadata
      ├── rawInfo
      ├── windows/{win_i}
      └── health_notes/{noteId}
  ```

This structure ensures scalability and compatibility with future analytics and AI pipelines.

---

## 🧠 ECG Processing Design
**Window-Based Segmentation (Strict Sample Logic)**

- **Sampling Rate:** 125 Hz
- **Window Size:** 10 seconds
- **Samples per Window:** 1250
- **No padding**
- **No sample dropping**
- **Partial final window supported**

**Strict Verification Rule:**
> `uploadedSampleCount` == `localTotalSamples`

This guarantees:
- Complete data integrity
- Deterministic segmentation
- AI model compatibility
- Clean feature extraction (HRV, RR intervals)
- Reliable time-series ML training

---

## ✏️ Health Note System

- **1 Session : 1 Health Note**
- **Full offline CRUD support**
- **Automatic cloud synchronization**

**Real-time sync status indicator:**

| Status | Meaning |
| :--- | :--- |
| ⏳ Pending | Waiting for sync |
| 🔄 Syncing | Currently syncing |
| ☁️✓ Synced | Successfully uploaded |
| ❌ Error | Sync failed |

Both Firestore and SQLite states are updated consistently without overwriting ECG sample data.

---

## 📱 Core Features

- **BLE ECG Device Integration**
- **Real-time ECG Monitoring**
- **Offline Session Recording**
- **Automatic Background Sync**
- **Health Note Management (1:1)**
- **Session History Interface**
- **ECG Signal Playback**
- **JSON Export**
- **Sync Status Indicators**
- **Data Integrity Guard System**

---

## 🛠 Technology Stack

### Mobile Application
- **Flutter**
- **Dart**

### Local Storage
- **SQLite** (sqflite)
- **SharedPreferences**

### Cloud Backend
- **Firebase Core**
- **Cloud Firestore**

### Connectivity
- **flutter_blue_plus** (BLE communication)
- **Custom NetworkService** (internet detection)

### Architecture Patterns
- **Provider** (State Management)
- **Repository Pattern**
- **Service Layer Abstraction**
- **Offline-First Sync Architecture**

---

## 🔐 Data Integrity Strategy

The system implements:
- **Strict sample count verification** before sync
- **Stale window detection and cleanup**
- **Partial window handling**
- **Dedicated sync-status-only update methods**
- **Guard clauses** to prevent invalid writes
- **Non-destructive model updates** (ECG data protection)

---

## 📂 Project Structure (Simplified)

```
lib/
 ├── models/
 ├── providers/
 ├── repositories/
 ├── services/
 ├── screens/
 ├── widgets/
 └── main.dart
```

---

## ☁ Firebase Setup

1. Create a Firebase Project
2. Enable Firestore Database
3. Add `google-services.json`
4. Run:
   ```bash
   flutter pub get
   flutter run
   ```

---

## 📌 Development Status

- ✅ Offline-first architecture implemented
- ✅ Window-based ECG segmentation system
- ✅ Automatic sync with verification
- ✅ Health Note 1:1 sync logic
- 🔄 AI-based abnormal detection (Planned)

---

## 🎓 Academic Context

Developed as a **Capstone Project in Computer Engineering & Artificial Intelligence** at Walailak University.

**Primary focus areas:**
- Medical data system architecture
- Edge-to-cloud synchronization design
- Scalable ECG time-series modeling
- AI integration readiness

---

## 👨💻 Author

**Thanaphat Chainarong**  
Computer Engineering & AI Student  
Walailak University

---

## 📌 Summary

> **SmartHeart Care** is not merely an ECG viewer — it is a structured, scalable, *offline-first* medical data platform designed to support future **AI-based abnormal heart rhythm detection**.
