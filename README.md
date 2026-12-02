# Sensei AI — shaxsiy AI ustoz

Sensei AI — o‘quvchini avval taniydigan, bilim darajasini aniqlaydigan va tayyor javobni darhol bermasdan, savol hamda kichik ishoralar orqali o‘rgatadigan shaxsiy AI ustoz MVP.

Interfeys va AI javoblari siz yuborgan yangi o‘zbek yozuvida ishlaydi: **Ö/ö, Ğ/ğ, Ş/ş, Ç/ç, ʼ**. Masalan: `özbek`, `ğişt`, `şahar`, `çoy`, `maʼno`.

## 1. O‘rnatish

Python 3.11 yoki undan yangi versiya kerak.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

## 2. Gemini API kalitini sozlash (ixtiyoriy)

1. Google AI Studio: https://aistudio.google.com/app/apikey sahifasidan API kalit oling.
2. `.env.example` faylidan `.env` nomi bilan nusxa yarating.
3. `GEMINI_API_KEY=` qatoriga kalitni kiriting. Model nomini `GEMINI_MODEL` orqali o‘zgartirish mumkin; standart qiymat `gemini-3.8-flash`.

API kaliti bo‘lmasa yoki Gemini so‘rovi xato qaytarsa, ilova DEMO REJIMga o‘tadi. Profil, daraja aniqlash, dars chati va quiz ishlashda davom etadi. YouTube video tahlili uchun haqiqiy Gemini API kaliti kerak.

## 3. Ishga tushirish

```bash
uvicorn app.main:app --reload
```

Brauzerda http://127.0.0.1:8000 manzilini oching. API hujjatlari: http://127.0.0.1:8000/docs.

SQLite bazasi birinchi ishga tushishda avtomatik yaratiladi: `sensei_ai.db`.

## MVP funksiyalari

- Ism va fan tanlash: IELTS Writing, SAT Math yoki Ingliz tili.
- 5 savolli diagnostika va boshlang‘ich / o‘rta / yuqori daraja.
- Darajaga va oldingi xatolarga mos dars chati.
- Javobni darhol bermasdan, o‘quvchini keyingi fikrlash qadamiga yo‘naltirish.
- 5 ta savolli quiz; javoblar quiz tugamaguncha brauzerga yuborilmaydi.
- Xatolar va zaif mavzularni profilga saqlash.
- Paste hodisasi, juda tez yuborilgan uzun javob yoki tayyor javob so‘rovida muloyim “Sensei eslatmasi”. Bu signallar aldash isboti emas.
- Ommaviy YouTube havolasidan video konspekt, atamalar va 3 ta quiz savoli (Gemini API kerak).
- Progress: daraja, natijalar, zaif mavzular va kunlik streak.

## 3 daqiqalik demo ssenariysi

- **0:00–0:25:** ism kiriting, IELTS Writing / SAT Math / Ingliz tilidan birini tanlang.
- **0:25–1:00:** 5 ta diagnostika savoliga javob bering va daraja kartasini ko‘rsating.
- **1:00–1:40:** chatda `3x + 5 = 20 ni qanday yechaman?` deb yozing. Sensei tayyor javob bermay, avval qaysi amalni bajarishni so‘raydi.
- **1:40–2:05:** chatga tayyor matnni joylashtirish signalini ko‘rsating. Sensei ayblamasdan sababini so‘raydi va osonroq qadam taklif qiladi.
- **2:05–2:40:** 5 savolli quizni bajaring, natija va zaif mavzularni ko‘rsating.
- **2:40–3:00:** Progress bo‘limida daraja, to‘g‘ri javoblar foizi va streakni ko‘rsating.

Video bo‘limini ko‘rsatish uchun Gemini API kaliti va hammaga ochiq YouTube havolasi kerak. Video ochilmasa, ilova mazmunni to‘qib chiqarmaydi — tushunarli xabar beradi.

## Ishga tushirishdan oldingi tekshiruv

- [ ] `.env` fayli mavjud yoki DEMO REJIMda ishlatish rejalashtirilgan.
- [ ] `pip install -r requirements.txt` xatosiz yakunlandi.
- [ ] `uvicorn app.main:app --reload` serverni ishga tushirdi.
- [ ] Ism va fan tanlash ishlaydi.
- [ ] Diagnostika 5 ta savolni qabul qiladi.
- [ ] Dars chati tayyor javobni darhol ochmaydi.
- [ ] Quiz natijasi va zaif mavzular saqlanadi.
- [ ] Progress sahifasi ma’lumot ko‘rsatadi.
- [ ] Yangi yozuv misollari tekshirildi: `özbek`, `ğişt`, `şahar`, `çoy`, `maʼno`.

## Papka tuzilishi

```text
Sensei-AI/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── ai.py
│   ├── prompts.py
│   ├── demo_data.py
│   ├── orthography.py
│   ├── routes/api.py
│   └── static/
│       ├── index.html
│       ├── css/style.css
│       ├── js/app.js
│       └── assets/favicon.svg
├── tests/
├── .env.example
├── requirements.txt
└── README.md
```

## Eslatmalar

- Gemini API kaliti serverdagi `.env` faylida qoladi; brauzerga yuborilmaydi.
- Hozirgi MVP profilni ism bo‘yicha qayta topadi; bu to‘liq autentifikatsiya tizimi emas.
- Paste va yozish vaqti — faqat o‘rganish jarayoniga oid signal. Ular o‘quvchining aldashini isbotlamaydi.
- Demo daraja bahosi soddalashtirilgan. Haqiqiy diagnostika uchun Gemini javobi yoki pedagogik baholash kerak.
- Video tahlili faqat Gemini qo‘llaydigan ochiq YouTube videolari uchun ishlaydi.
