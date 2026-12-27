# YouTube Automation Studio

เว็บแอปที่รันบนเครื่องของคุณเอง ใช้เปลี่ยนไอเดียเป็นวิดีโอ แล้วอัปโหลดขึ้น YouTube

![หน้าสตูดิโอของ YouTube Automation Studio](SCREENSHOT.PNG)

**ทำอะไรได้บ้าง**

- พิมพ์ไอเดีย แล้วให้ AI เขียนชื่อ คำอธิบาย และพรอมป์ต์ของแต่ละซีน (1–30 ซีน)
- สร้างวิดีโอผ่าน OpenRouter แล้วรวมทุกซีนเป็นไฟล์ MP4 เดียว
- ใส่เสียงพากย์ ElevenLabs Eleven v3 (ใช้คีย์ OpenRouter เดียวกัน)
- อัปโหลดขึ้น YouTube ทันที หรือตั้งเวลาเผยแพร่
- ดูสถิติและรายการวิดีโอของช่อง

## 🎓 คอร์สเรียนจากลุงวิศวกร

อยากเข้าใจเบื้องหลังโปรเจกต์นี้ หรือสร้างภาพและวิดีโอ AI บนเครื่องตัวเอง เรียนต่อได้กับ 2 คอร์สนี้

<table>
<tr>
<td width="50%" valign="top">

<a href="https://uncle-engineer.com/course/youtube-api/"><img src="https://uncle-engineer.com/media/file_00000000075892118733510262eabf71.png" alt="คอร์ส YouTube API 101" width="100%"></a>

**[YouTube API 101: AI Video Generation & YouTube Automation](https://uncle-engineer.com/course/youtube-api/)**

Mini-Workshop 1 วันเต็ม สร้างระบบจัดการช่อง YouTube อัตโนมัติด้วย Python

- สร้างวิดีโอด้วย OpenRouter และตัดต่อด้วย FFmpeg
- อัปโหลดและตั้งเวลาผ่าน OAuth 2.0
- ติดตามสถิติด้วย API Key และ Dashboard
- เรียนออนไลน์ ดูย้อนหลังได้

**[👉 ดูรายละเอียดและสมัครเรียน](https://uncle-engineer.com/course/youtube-api/)**

</td>
<td width="50%" valign="top">

<a href="https://uncle-engineer.com/course/comfyui-image-video-generation/"><img src="https://uncle-engineer.com/media/7b76cf94-90f6-42cc-866c-36f6acf429f5.png" alt="คอร์ส ComfyUI 101" width="100%"></a>

**[ComfyUI 101: Local AI Image & Video Generation](https://uncle-engineer.com/course/comfyui-image-video-generation/)**

10 EP รวม 20 ชั่วโมง สร้างภาพและวิดีโอด้วย AI บนเครื่องตัวเองด้วย GPU NVIDIA

- เริ่มส่วน ComfyUI ได้โดยไม่ต้องเขียนโปรแกรม
- สร้างตัวละครต่อเนื่อง และเปลี่ยนภาพนิ่งเป็นวิดีโอ
- ต่อยอดเป็น API และหน้าเว็บด้วย Django
- เรียนสดออนไลน์ เริ่ม 27 มกราคม 2570 ดูย้อนหลังได้

**[👉 ดูรายละเอียดและสมัครเรียน](https://uncle-engineer.com/course/comfyui-image-video-generation/)**

</td>
</tr>
</table>

ราคาและโปรโมชันล่าสุดดูได้ที่หน้าคอร์ส · สอบถามที่ LINE `@uncleengineer` หรือ[เพจลุงวิศวกร สอนคำนวณ](https://www.facebook.com/UncleEngineer/)

## สารบัญ

1. [สิ่งที่ต้องเตรียม](#1-สิ่งที่ต้องเตรียม)
2. [ติดตั้งโปรแกรม](#2-ติดตั้งโปรแกรม)
3. [สร้างโปรเจกต์ใน Google Cloud และเปิด YouTube API](#3-สร้างโปรเจกต์ใน-google-cloud-และเปิด-youtube-api)
4. [สร้าง YouTube API Key](#4-สร้าง-youtube-api-key)
5. [สร้าง OAuth 2.0 Client](#5-สร้าง-oauth-20-client)
6. [ทดสอบ API Key และ OAuth](#6-ทดสอบ-api-key-และ-oauth)
7. [เปิดโปรแกรมและเชื่อมต่อช่อง](#7-เปิดโปรแกรมและเชื่อมต่อช่อง)
8. [สร้างและอัปโหลดวิดีโอแรก](#8-สร้างและอัปโหลดวิดีโอแรก)
9. [โควตาและข้อจำกัด](#9-โควตาและข้อจำกัด)
10. [แก้ปัญหาที่พบบ่อย](#10-แก้ปัญหาที่พบบ่อย)
11. [ความปลอดภัย](#11-ความปลอดภัย)
12. [สำหรับนักพัฒนา](#12-สำหรับนักพัฒนา)

## 1. สิ่งที่ต้องเตรียม

| สิ่งที่ต้องมี | ใช้ทำอะไร |
| --- | --- |
| [Python](https://www.python.org/downloads/) 3.11 ขึ้นไป | รันโปรแกรม |
| [FFmpeg](https://ffmpeg.org/download.html) (รวม FFprobe) | รวมซีนและใส่เสียงพากย์ |
| บัญชี Google ที่มีช่อง YouTube | อัปโหลดวิดีโอ |
| [OpenRouter API key](https://openrouter.ai/keys) และเครดิต | สร้างพรอมป์ต์ วิดีโอ และเสียง (มีค่าใช้จ่าย) |

### API Key กับ OAuth 2.0 ต่างกันอย่างไร

| | API Key | OAuth 2.0 |
| --- | --- | --- |
| ใช้ทำอะไร | อ่านข้อมูล**สาธารณะ** เช่น สถิติช่อง | ทำงาน**ในนามเจ้าของช่อง** เช่น อัปโหลด และดูคลิปส่วนตัว |
| ต้องล็อกอิน Google ไหม | ไม่ต้อง | ต้องล็อกอินและกดอนุญาต |
| สิ่งที่ได้มา | ข้อความหนึ่งบรรทัด | ไฟล์ `client_secret_….json` |
| จำเป็นกับโปรแกรมนี้ไหม | ไม่บังคับ หากเชื่อมต่อ OAuth แล้ว | **จำเป็น** หากต้องการอัปโหลด |

## 2. ติดตั้งโปรแกรม

ดาวน์โหลดโค้ด

```powershell
git clone https://github.com/UncleLabsBlacksmith/YouTube-Automation.git
```

```powershell
cd YouTube-Automation
```

ติดตั้งไลบรารี

```powershell
python -m pip install -r requirements.txt
```

ตรวจว่าเรียก FFmpeg และ FFprobe ได้

```powershell
ffmpeg -version
```

```powershell
ffprobe -version
```

ถ้าไม่พบคำสั่ง ให้เพิ่ม FFmpeg ใน PATH หรือวาง `ffmpeg.exe` และ `ffprobe.exe` ไว้ข้าง `app.py`

## 3. สร้างโปรเจกต์ใน Google Cloud และเปิด YouTube API

> ชื่อเมนูอ้างอิงเอกสาร Google เมื่อเดือนธันวาคม 2026 หน้าจอจริงอาจต่างไปเล็กน้อย

1. เปิด [Google Cloud Console](https://console.cloud.google.com/) แล้วล็อกอิน
2. กดตัวเลือกโปรเจกต์ที่แถบด้านบน แล้วเลือก **New Project**
3. ตั้งชื่อ เช่น `youtube-automation` แล้วกด **Create**
4. **เลือกโปรเจกต์ที่เพิ่งสร้าง** จากแถบด้านบน
5. เปิดหน้า [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) แล้วกด **Enable**

ทำขั้นตอนที่ 4 และ 5 ในโปรเจกต์เดียวกันนี้ทั้งหมด ก่อนกดสร้างอะไร ให้ดูชื่อโปรเจกต์ที่แถบด้านบนทุกครั้ง

## 4. สร้าง YouTube API Key

ข้ามขั้นตอนนี้ได้ หากจะเชื่อมต่อด้วย OAuth อย่างเดียว

### 4.1 สร้างคีย์

1. ไปที่ **APIs & Services → [Credentials](https://console.cloud.google.com/apis/credentials)**
2. กด **Create credentials → API key**
3. ตั้งชื่อ เช่น `youtube-studio-key`
4. ที่ **API restrictions** เลือกเฉพาะ **YouTube Data API v3** (Console บังคับให้เลือกอย่างน้อยหนึ่ง API)
   - ถ้าไม่เห็นในรายการ ให้กลับไปกด Enable ตามขั้นตอนที่ 3
5. ไม่ต้องเลือก **Authenticate API calls through a service account**
6. ที่ **Application restrictions** เลือกตามการใช้งาน
   - **None** เริ่มใช้ได้ง่ายที่สุด
   - **IP addresses** ปลอดภัยกว่า เหมาะกับเน็ตที่มี public IP คงที่
   - อย่าเลือก **Websites**, **Android apps** หรือ **iOS apps** เพราะโปรแกรมเรียก API จาก Python
7. กด **Create** แล้วคัดลอกคีย์

### 4.2 นำคีย์มาใส่ในโปรแกรม

สร้างไฟล์ `youtube-apikey.txt` ข้าง `app.py` แล้ววางคีย์บรรทัดเดียว ไม่ต้องมีเครื่องหมายคำพูด

```text
YOUR_YOUTUBE_API_KEY
```

หรือใส่ภายหลังที่ปุ่มเฟือง **ตั้งค่า** ในช่อง **YouTube Data API key** ซึ่งจะบันทึกลง `.env` ถ้าใส่ไว้ทั้งสองที่ โปรแกรมจะใช้ค่าใน `.env` ส่วนสคริปต์ทดสอบในขั้นตอนที่ 6 อ่านเฉพาะ `youtube-apikey.txt`

### 4.3 ดูข้อมูลช่องด้วย API Key อย่างเดียว

ถ้ายังไม่เชื่อมต่อ OAuth ต้องระบุ Channel ID (ขึ้นต้นด้วย `UC`) ในหน้า **ตั้งค่า** ด้วย ดู ID ของช่องคุณได้ที่ [YouTube Advanced settings](https://www.youtube.com/account_advanced)

## 5. สร้าง OAuth 2.0 Client

### 5.1 ตั้งค่าแอปครั้งแรก

1. ไปที่ **[Google Auth platform](https://console.cloud.google.com/auth/overview) → Branding**
2. ถ้ายังไม่เคยตั้งค่า ให้กด **Get started**
3. กรอก **App name** เช่น `YouTube Automation Studio` และเลือก **User support email**
4. ที่ **Audience** เลือก **External**
   - **Internal** ใช้ได้เฉพาะบัญชีในองค์กร Google Workspace เดียวกัน
5. กรอกอีเมลที่ **Contact information**
6. อ่านและยอมรับนโยบาย แล้วกด **Continue → Create**

### 5.2 เพิ่ม Test user

แอป External ที่มีสถานะ **Testing** ล็อกอินได้เฉพาะบัญชีที่เพิ่มไว้

1. ไปที่ **Google Auth platform → [Audience](https://console.cloud.google.com/auth/audience)**
2. ที่ **Test users** กด **Add users**
3. ใส่อีเมล Google ที่ใช้จัดการช่อง YouTube แล้วกด **Save**

### 5.3 เพิ่มสิทธิ์ (Scopes)

1. ไปที่ **Google Auth platform → [Data Access](https://console.cloud.google.com/auth/scopes)**
2. กด **Add or remove scopes**
3. เลือกสองรายการนี้ หรือวางในช่องเพิ่ม scope เอง

   ```text
   https://www.googleapis.com/auth/youtube.upload
   https://www.googleapis.com/auth/youtube.readonly
   ```

4. กด **Update** แล้วกด **Save**

เมื่อบันทึกแล้ว ตาราง **Your sensitive scopes** ควรมีแค่สองรายการนี้

| Scope | ข้อความที่ Google แสดง | โปรแกรมใช้ทำอะไร |
| --- | --- | --- |
| `.../auth/youtube.upload` | Manage your YouTube videos | อัปโหลดวิดีโอ |
| `.../auth/youtube.readonly` | View your YouTube account | อ่านข้อมูลช่องและรายการวิดีโอ รวมถึงคลิปส่วนตัว |

ถ้ามีรายการอื่น เช่น `youtube`, `youtube.force-ssl`, `youtubepartner` หรือ `yt-analytics-monetary.readonly` ให้ลบออกแล้วกด **Save** เพราะโปรแกรมนี้ไม่ได้ใช้ และถ้าส่งแอปให้ Google ยืนยันภายหลัง จะต้องชี้แจงเหตุผลของทุก scope ที่ขอ

### 5.4 สร้าง Client แบบ Desktop app

1. ไปที่ **Google Auth platform → [Clients](https://console.cloud.google.com/auth/clients)**
2. กด **Create client**
3. ที่ **Application type** เลือก **Desktop app**
   - อย่าเลือก **Web application** แม้โปรแกรมจะเปิดในเบราว์เซอร์ แบบ Desktop app ไม่ต้องตั้ง Redirect URI
4. ตั้งชื่อ เช่น `Studio Desktop` แล้วกด **Create**
5. **ดาวน์โหลดไฟล์ JSON ทันที** เพราะ Google ให้ดูและดาวน์โหลด client secret ฉบับเต็มได้ครั้งเดียวตอนสร้าง

ถ้าทำไฟล์หาย ให้สร้าง Client ใหม่ หรือเปิด Client เดิมแล้วกด **Add secret**

### 5.5 วางไฟล์ในโปรเจกต์

ย้ายไฟล์ที่ดาวน์โหลดมาไว้ข้าง `app.py` ใช้ชื่อเดิมได้ แต่ต้องขึ้นต้นด้วย `client_secret` ลงท้ายด้วย `.json` และ**มีเพียงไฟล์เดียว**

```text
YouTube-Automation/
├── app.py
├── client_secret_xxxxx.apps.googleusercontent.com.json
├── youtube-apikey.txt      ← ถ้าใช้ API Key
└── ...
```

ไฟล์ที่ถูกต้องจะขึ้นต้นด้วย `{"installed":` ถ้าเป็น `{"web":` แปลว่าเลือกประเภท Client ผิด

### 5.6 Testing หรือ In production

| สถานะ | ผลที่ได้ |
| --- | --- |
| **Testing** | ใช้ได้เฉพาะ Test users (สูงสุด 100 บัญชี) และ**ต้องเชื่อมต่อใหม่ทุก 7 วัน** |
| **In production** | ไม่มีกำหนดหมดอายุ 7 วันแบบ Testing แต่จะเห็นคำเตือนจนกว่าแอปจะผ่านการยืนยัน และรับผู้ใช้ใหม่ได้รวม 100 คน |

เริ่มจาก **Testing** ก่อนได้ เมื่อต้องการใช้ต่อเนื่อง ให้กด **Publish app** ที่หน้า **Audience** แล้วเชื่อมต่อช่องอีกครั้ง

## 6. ทดสอบ API Key และ OAuth

ทดสอบ API Key

```powershell
python test_youtube_credentials.py api-key
```

ทดสอบ OAuth (เบราว์เซอร์จะเปิดหน้าล็อกอิน Google)

```powershell
python test_youtube_credentials.py oauth
```

ถ้าสำเร็จจะขึ้น `[PASS]` ส่วน `[FAIL]` จะบอกสาเหตุ การทดสอบ OAuth นี้ขอเฉพาะสิทธิ์อ่านและไม่บันทึกการล็อกอิน จึงยังต้องเชื่อมต่อช่องในขั้นตอนถัดไป

## 7. เปิดโปรแกรมและเชื่อมต่อช่อง

1. ดับเบิลคลิก `Start Studio.cmd` หรือรันคำสั่งนี้

   ```powershell
   python app.py
   ```

2. เปิด <http://localhost:5077> **บนเครื่องที่รันโปรแกรม** เพราะหน้าล็อกอิน Google จะเปิดบนเครื่องนั้น
3. กดปุ่มเฟือง ใส่ **OpenRouter key** แล้วกด **บันทึก**
4. กด **เชื่อมต่อช่อง** ที่มุมขวาบน
5. เลือกบัญชี Google และช่องที่ต้องการอัปโหลด
6. ถ้าพบ **Google hasn't verified this app** ให้ตรวจว่าเป็นแอปที่คุณสร้างเอง แล้วกด **Continue** หรือ **Advanced → Go to …**
7. อนุญาต**ทั้งสองสิทธิ์** ให้เสร็จภายใน 4 นาที
8. กลับมาที่ Studio ปุ่มจะเปลี่ยนเป็น **เชื่อมต่อแล้ว**

ถ้าต้องการเปลี่ยนช่องหรือเชื่อมต่อใหม่ ให้กดปุ่มเดิมอีกครั้ง

## 8. สร้างและอัปโหลดวิดีโอแรก

1. พิมพ์ไอเดียในหน้า **สตูดิโอ**
2. เลือกจำนวนซีน สัดส่วนภาพ เสียงพากย์ และการมองเห็น แนะนำให้เริ่มจาก **Private**
3. กด **สร้างพรอมป์ต์** แล้วตรวจแก้ชื่อ คำอธิบาย และแต่ละซีน
4. กด **Generate · เข้าคิวสร้าง** (เริ่มใช้เครดิตวิดีโอตั้งแต่ขั้นตอนนี้)
5. เมื่อเสร็จ กด **ดูวิดีโอ** เพื่อตรวจ
6. กด **อัปโหลดตอนนี้** หรือตั้งเวลาในหน้าแก้ไขโปรเจกต์

**เรื่องการตั้งเวลา:** Studio จะเริ่มอัปโหลดเมื่อถึงเวลา จึงต้องเปิดโปรแกรมและเครื่องไว้ ถ้าเลยกำหนดเกิน 5 นาที โปรแกรมจะไม่อัปโหลดให้ และต้องตั้งเวลาใหม่

## 9. โควตาและข้อจำกัด

โควตาเริ่มต้นต่อโปรเจกต์ Google Cloud (Google อาจเปลี่ยนแปลงได้)

| การใช้งาน | โควตาต่อวัน |
| --- | --- |
| อัปโหลดวิดีโอ (`videos.insert`) | 100 ครั้ง |
| ค้นหา (`search.list`) — โปรแกรมนี้ไม่ได้ใช้ | 100 ครั้ง |
| คำสั่งอื่นรวมกัน | 10,000 หน่วย |

- เปิดหรือรีเฟรชแดชบอร์ดช่องหนึ่งครั้งใช้ประมาณ 3 หน่วย
- โควตารีเซ็ตเที่ยงคืนเวลาแปซิฟิก ตรงกับ 14:00 หรือ 15:00 น. ของไทย
- ดูยอดใช้งานได้ที่ [Quotas](https://console.cloud.google.com/iam-admin/quotas)
- ตั้งแต่ 2 พฤศจิกายน 2026 โปรเจกต์ที่ยังไม่ผ่าน audit อัปโหลดแบบ Public และ Unlisted ได้แล้ว คู่มือเก่าที่บอกว่าวิดีโอจะถูกล็อกเป็น Private จึงไม่ตรงกับปัจจุบัน

## 10. แก้ปัญหาที่พบบ่อย

| อาการ | วิธีแก้ |
| --- | --- |
| `Error 403: access_denied` | เพิ่มอีเมลที่ใช้ล็อกอินใน **Audience → Test users** |
| `org_internal` | แอปตั้งเป็น Internal ให้ใช้บัญชีในองค์กร หรือเปลี่ยนเป็น External |
| `redirect_uri_mismatch` | สร้าง Client ใหม่เป็นแบบ **Desktop app** |
| `ต้องมี client_secret*.json หนึ่งไฟล์…` | วางไฟล์ข้าง `app.py` และเหลือไว้ไฟล์เดียว |
| `กรุณาให้สิทธิ์อ่านและอัปโหลดวิดีโอทั้งสองสิทธิ์` | เชื่อมต่อใหม่และติ๊กอนุญาตให้ครบ |
| เคยใช้ได้ แต่ขึ้น `RefreshError` | การอนุญาตหมดอายุหรือถูกเพิกถอน ให้เชื่อมต่อช่องใหม่ ([ดูเรื่อง 7 วัน](#56-testing-หรือ-in-production)) |
| `YouTube HTTP 403` | ตรวจว่าเปิด YouTube Data API v3 แล้ว ข้อจำกัดของคีย์ถูกต้อง และโควตายังเหลือ |
| `ไม่พบช่อง YouTube` | บัญชีที่เลือกยังไม่มีช่อง หรือ Channel ID ไม่ถูกต้อง |
| `ต้องติดตั้ง FFmpeg และ FFprobe…` | ดู[ขั้นตอนที่ 2](#2-ติดตั้งโปรแกรม) |
| สถานะ **ตรวจสอบการอัปโหลด** | เช็กใน [YouTube Studio](https://studio.youtube.com/) ก่อนส่งใหม่ เพราะคลิปอาจขึ้นไปแล้ว |

## 11. ความปลอดภัย

- **ห้ามแชร์หรือ commit ไฟล์ลับ** ได้แก่ `.env`, `client_secret*.json`, `youtube-apikey.txt` และ `studio_data/` ซึ่งเก็บ token ของช่องไว้ ไฟล์เหล่านี้อยู่ใน `.gitignore` แล้ว
- **Studio ไม่มีระบบล็อกอิน** และเปิดรับการเชื่อมต่อจากทุกเครือข่ายที่เครื่องต่ออยู่ คนที่เข้าหน้าเว็บได้จะสั่งอัปโหลดและใช้เครดิตของคุณได้ จึงควรใช้เฉพาะเครือข่ายที่ไว้ใจ และอย่าเปิดพอร์ต 5077 สู่อินเทอร์เน็ต
- ถ้า API Key หลุด ให้ลบคีย์ใน Credentials แล้วสร้างใหม่
- ถ้า client secret หลุด ให้เพิ่ม secret ใหม่ แล้วปิดและลบอันเก่า
- ถ้า `studio_data/youtube.json` หลุด ให้ถอนสิทธิ์แอปที่ [Google Account connections](https://myaccount.google.com/connections)

`Allow-StudioNetwork.ps1` ใช้เปิด Windows Firewall ให้เครื่องอื่นในวง Wi-Fi หรือ Tailscale สคริปต์นี้ระบุ IP ชื่อการ์ดเครือข่าย และตำแหน่ง Python ของเครื่องผู้พัฒนาไว้ ต้องแก้ให้ตรงกับเครื่องคุณก่อนรัน ถ้าใช้เครื่องเดียวไม่ต้องรัน

## 12. สำหรับนักพัฒนา

| ไฟล์ | หน้าที่ |
| --- | --- |
| `app.py` | เว็บเซิร์ฟเวอร์และ API |
| `studio.py` | โปรเจกต์ คิวงาน และการตั้งเวลา |
| `providers.py` | เชื่อมต่อ YouTube และ OpenRouter |
| `media.py` | OpenRouter client และ FFmpeg |
| `test_youtube_credentials.py` | ทดสอบ API Key และ OAuth |
| `ui/` | ซอร์สหน้าเว็บ ซึ่ง build ออกมาที่ `static/` |

ค่าที่บันทึกใน `.env`

```dotenv
OPENROUTER_API_KEY=
OPENROUTER_MODEL=
ELEVENLABS_VOICE_ID=
YOUTUBE_API_KEY=
YOUTUBE_CHANNEL_ID=
```

`STUDIO_PORT`, `STUDIO_DATA`, `FFMPEG_PATH` และ `FFPROBE_PATH` ต้องตั้งเป็น environment variable ของระบบ ใส่ใน `.env` ไม่ได้ เช่น เปลี่ยนพอร์ต

```powershell
$env:STUDIO_PORT = "8080"; python app.py
```

ถ้าแก้ไฟล์ใน `ui/` ต้องมี Node.js แล้วติดตั้งและ build ใหม่

```powershell
npm ci
```

```powershell
npm run build
```

## เอกสารอ้างอิง

- [YouTube Data API: เริ่มต้นใช้งาน](https://developers.google.com/youtube/v3/getting-started) · [โควตา](https://developers.google.com/youtube/v3/determine_quota_cost) · [ประวัติการเปลี่ยนแปลง](https://developers.google.com/youtube/v3/revision_history)
- [การจัดการ API Key](https://docs.cloud.google.com/docs/authentication/api-keys)
- [ตั้งค่า OAuth consent](https://developers.google.com/workspace/guides/configure-oauth-consent) · [Audience](https://support.google.com/cloud/answer/15549945) · [OAuth Clients](https://support.google.com/cloud/answer/15549257)
