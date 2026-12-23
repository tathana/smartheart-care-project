# SmartHeart Care — AI-Driven Real-Time Cardiac Monitoring for the Elderly

SmartHeart Care is an end-to-end system for continuous ECG monitoring and AI-based arrhythmia
screening in elderly patients, built as a university capstone project (Walailak University,
Nov 2025 – Aug 2026).

It connects a clinical-grade wearable ECG sensor to a mobile app, a hybrid deep-learning engine,
and a doctor/caregiver dashboard — covering everything from signal acquisition to clinical
decision support.

> ⚠️ **Disclaimer**: This is a research/academic prototype for preventive health monitoring.
> It is **not** a certified medical device and is not intended for clinical diagnosis.

---

## 🔴 Live Demo

A free-tier demo is running at **[smartheart-care-project.onrender.com](https://smartheart-care-project.onrender.com)**.

- **Login**: `demo.doctor@smartheart.local` / `A2FRT5z058QPPA`
- **Mobile app demo video** (BLE + real-time ECG streaming): [Google Drive](https://drive.google.com/file/d/1skWfWGVnSSDNjIRi8kSBjG0i2AAC69Qy/view?usp=sharing)

> The demo account uses synthetic test data only — no real patient data. The system is still
> under active development and was designed with PDPA data-handling principles in mind.

---

## Why this project

Thailand entered a "complete aging society" in 2024 (20%+ of the population aged 60+), and
cardiovascular disease is the #1 cause of death globally. Most commercial wearables only report
heart rate, not the actual ECG waveform needed to detect arrhythmias — and most people only get
their heart rhythm checked during occasional hospital visits.

SmartHeart Care continuously captures real ECG waveforms and screens for four conditions:
**Normal, Atrial Fibrillation (AF), Premature Ventricular Contraction (PVC), and Premature
Atrial Contraction (PAC)** — classified per the ANSI/AAMI EC57 standard.

---

## System Architecture

![System Architecture](docs/architecture/System-Architecture.png)

| Layer | Component | Responsibility |
|---|---|---|
| **Edge** | `SmartHeart-Care-App/` (Flutter) | Connects to the Movesense/MAX-ECG-MONITOR wearable over BLE, streams real-time ECG, screens signal quality, uploads sessions |
| **Cloud** | `smart-heart-backend/` (FastAPI) | REST API, auth/RBAC, async AI orchestration, PostgreSQL/TimescaleDB storage |
| **Dashboard** | `smartheart-dashboard/` (React) | Role-based web dashboard for doctors and caregivers — session history, AI explanations, alerts |

---

## Hybrid AI Engine

Instead of a single model, diagnosis comes from two independent branches fused together:

| Branch | Model | Task | Macro F1 |
|---|---|---|---|
| Rhythm (macro, 10s window) | CNN-LSTM | Overall rhythm pattern (e.g. AF) | **0.833** |
| Morphology (micro, per-beat) | ResNet1D | P/QRS/T-wave shape abnormalities (e.g. PAC, PVC) | **0.954** |
| **Fused** (Hierarchical Late Fusion → MLP) | 20-D feature vector → 4-class output | Final diagnosis | **0.87** |

Trained on **the Trinity Dataset** (MIT-BIH Arrhythmia, PhysioNet AF Challenge 2017, MIT-BIH
SVDB) with strict **patient-wise splitting** (70:15:15) to avoid data leakage.

Additional safety layers on top of the raw model output:
- **Temperature Scaling** calibration — reduced Expected Calibration Error from 2.50% → **1.43%**
- **4-Gate Clinical Safety Gate** (flatline / signal quality / beat count / waveform stability) —
  100% rejection of flatline artifacts, 94.4% rejection of motion-noise artifacts, 0% false
  rejection of good signals (tested on 620 synthetic edge cases)
- Deep dive on the model development: [`docs/code-walkthrough/`](docs/code-walkthrough/),
  [`smart-heart-backend/smartheart_hybrid_engine_v1/README.md`](smart-heart-backend/smartheart_hybrid_engine_v1/README.md)

---

## Backend Highlights

- 16 REST endpoints (FastAPI + Swagger/OpenAPI), JWT (HS256) + bcrypt + constant-time login
- Role-based access control (patient / doctor / caregiver) with an explicit consent model —
  patients own their data and grant/revoke access themselves; default is always deny
- Asynchronous AI processing (upload responds in <1s, inference runs as a background task,
  written back in a single DB transaction)
- 18 single-responsibility service modules — see
  [`smart-heart-backend/README.md`](smart-heart-backend/README.md)

Full technical write-ups: [`smart-heart-backend/SERVICES_EXPLAINED.md`](smart-heart-backend/SERVICES_EXPLAINED.md),
[`smart-heart-backend/MAIN_PY_EXPLAINED.md`](smart-heart-backend/MAIN_PY_EXPLAINED.md)

---

## Tech Stack

**Mobile**: Flutter (Dart), BLE · **Backend**: Python, FastAPI, SQLAlchemy, PyTorch ·
**Database**: PostgreSQL 15 + TimescaleDB · **Dashboard**: React, Vite ·
**AI/GenAI**: CNN-LSTM, ResNet1D, scikit-learn, Google Gemini (optional LLM explanation) ·
**Infra**: Docker Compose, Nginx (reverse proxy + TLS), Google Cloud Platform (Compute Engine),
Render (current live demo)

---

## Running Locally

```bash
cd smart-heart-backend
cp production.env.example .env   # fill in POSTGRES_USER / POSTGRES_PASSWORD / POSTGRES_DB
docker compose up --build
```

This starts the FastAPI API (`:8000`, with `/docs` for Swagger UI) and a TimescaleDB instance.
The mobile app (`SmartHeart-Care-App/`) and dashboard (`smartheart-dashboard/`) are run
separately with `flutter run` and `npm run dev` respectively.

---

## Validation

- Tested with 10 elderly users following ISO 9241-11:2018 (usability) and ISO/IEC 25010:2023
  (software quality) — overall satisfaction **4.55 / 5.00 (91%)**
- Conducted under Walailak University human research ethics approval (WU-EC-EN-5-440-68)
- Deployed on Google Compute Engine (`asia-southeast1-a`), running continuously behind
  Nginx + TLS at `smartheart-care.duckdns.org`

---

## Repository Map

```
SmartHeart-Care-App/     Flutter mobile app (patient-facing)
smart-heart-backend/     FastAPI backend + Hybrid AI Engine + deployment config
smartheart-dashboard/    React dashboard (doctor/caregiver-facing)
docs/                    Code walkthroughs, exam-prep notes, presentation materials
detailedAI/              AI design deep-dives (e.g. late fusion explanation)
```
