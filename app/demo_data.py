from __future__ import annotations

from .orthography import normalize_new_uzbek

ASSESSMENT_QUESTIONS = {
    "ielts_writing": [
        "Universitet taʼlimi ish tajribasidan muhimroqmi? 2–3 gap bilan o‘z fikringni yoz.",
        "Online learning can be effective. Ushbu fikrni qo‘llab-quvvatlaydigan bitta sabab yoz.",
        "IELTS Writing Task 2 uchun bitta aniq topic sentence tuz.",
        "Although so‘zidan foydalanib bitta grammatik to‘g‘ri gap yoz.",
        "Writing jarayonida senga eng qiyini qaysi: idea, grammar, vocabulary yoki structure? Nega?",
    ],
    "sat_math": [
        "3x + 5 = 20. Avval qaysi amalni bajarish kerak? Sababini yoz.",
        "y = 2x + 3 tenglamasida slope qaysi son? Qanday bilding?",
        "x² + 5x + 6 ifodasini ko‘paytuvchilarga ajratishni qayerdan boshlaysan?",
        "2x = 14 bo‘lsa, x ni topish yo‘lini bosqichma-bosqich tushuntir.",
        "80 ning 25 foizini topish uchun qanday hisoblashni tanlaysan?",
    ],
    "english": [
        "Introduce yourself in English using 2–3 sentences.",
        "Complete the sentence and explain: Yesterday I ___ to school. (go / went)",
        "Write one English sentence using the word because.",
        "What is the difference between Present Simple and Past Simple? Give one example.",
        "Which skill is the most difficult for you: grammar, vocabulary, reading or speaking? Why?",
    ],
}

DEMO_QUIZZES = {
    "sat_math": {
        "title": "SAT Math — asosiy algebra",
        "questions": [
            {"question": "3x + 5 = 20. Avval qaysi amalni bajarasan?", "options": ["Har ikki tomondan 5 ni ayiraman", "3 ga qo‘shaman", "20 ni 5 ga bo‘laman", "x ni 5 ga ko‘paytiraman"], "correct_index": 0, "explanation": "Avval x qatnashgan hadni ajratish uchun har ikki tomondan 5 ayiriladi. Keyingi qadamda 3 ga bo‘lish mumkin.", "topic": "Chiziqli tenglamalar"},
            {"question": "y = 2x + 3 tenglamasida slope qaysi son?", "options": ["3", "2", "x", "5"], "correct_index": 1, "explanation": "y = mx + b ko‘rinishida x oldidagi koeffitsiyent slope hisoblanadi. Bu yerda u 2.", "topic": "Slope va chiziqli funksiya"},
            {"question": "x² + 5x + 6 ifodani ajratishda qaysi juftlik 5 va 6 shartini bajaradi?", "options": ["1 va 6", "2 va 3", "1 va 5", "3 va 3"], "correct_index": 1, "explanation": "2 + 3 = 5 va 2 × 3 = 6. Shuning uchun ifoda (x + 2)(x + 3) bo‘ladi.", "topic": "Ko‘paytuvchilarga ajratish"},
            {"question": "2x = 14 bo‘lsa, x ni topish uchun nima qilasan?", "options": ["14 ga 2 qo‘shaman", "14 dan 2 ayiraman", "Har ikki tomonni 2 ga bo‘laman", "14 ni 2 ga ko‘paytiraman"], "correct_index": 2, "explanation": "x oldidagi 2 ko‘paytuvchini yo‘qotish uchun tenglamaning ikki tomonini 2 ga bo‘lamiz.", "topic": "Tenglamani yechish"},
            {"question": "80 ning 25 foizi qancha?", "options": ["10", "15", "20", "25"], "correct_index": 2, "explanation": "25% = 1/4. 80 ni 4 ga bo‘lsak, 20 chiqadi.", "topic": "Foizlar"},
        ],
    },
    "english": {
        "title": "Ingliz tili — grammar asoslari",
        "questions": [
            {"question": "He, she, it bilan Present Simple'da feʼlga odatda nima qo‘shiladi?", "options": ["-ed", "-s yoki -es", "-ing", "Hech narsa"], "correct_index": 1, "explanation": "Present Simple'da he, she, it bilan feʼlning uchinchi shaxs birlik shakli ishlatiladi: works, watches.", "topic": "Present Simple"},
            {"question": "To‘g‘ri variantni tanla: Yesterday I ___ to school.", "options": ["go", "goes", "went", "going"], "correct_index": 2, "explanation": "Yesterday o‘tgan vaqtni bildiradi, shuning uchun go feʼlining Past Simple shakli went ishlatiladi.", "topic": "Past Simple"},
            {"question": "Because odatda gapda nimani bildiradi?", "options": ["Sabab", "Qarama-qarshilik", "Vaqt", "Shart"], "correct_index": 0, "explanation": "Because sababni bildiradi: I stayed home because I was ill.", "topic": "Linking words"},
            {"question": "Qaysi gap grammatik jihatdan to‘g‘ri?", "options": ["She have a book.", "She has a book.", "She having a book.", "She haves a book."], "correct_index": 1, "explanation": "She bilan have feʼlining shakli has bo‘ladi.", "topic": "Subject–verb agreement"},
            {"question": "She has lived here ___ 2020.", "options": ["for", "since", "during", "at"], "correct_index": 1, "explanation": "Since aniq boshlanish nuqtasi bilan ishlatiladi: since 2020.", "topic": "Present Perfect"},
        ],
    },
    "ielts_writing": {
        "title": "IELTS Writing — yozuv tuzilishi",
        "questions": [
            {"question": "IELTS Writing Task 2 introduction qismida nima bo‘lishi kerak?", "options": ["Faqat misollar", "Mavzuni qayta ifodalash va aniq pozitsiya", "Faqat conclusion", "Yangi statistikalar ro‘yxati"], "correct_index": 1, "explanation": "Introduction mavzuni tanishtiradi va essay qaysi pozitsiyani himoya qilishini bildiradi.", "topic": "Essay structure"},
            {"question": "Topic sentence'ning asosiy vazifasi nima?", "options": ["Paragrafning asosiy fikrini bildirish", "Barcha misollarni sanash", "Conclusion yozish", "So‘zlar sonini oshirish"], "correct_index": 0, "explanation": "Topic sentence paragrafning markaziy fikrini ko‘rsatadi.", "topic": "Topic sentence"},
            {"question": "Coherence nimaga tegishli?", "options": ["Faqat imloga", "Fikrlarning mantiqiy tartibi va bog‘lanishiga", "Faqat murakkab so‘zlarga", "Faqat essay uzunligiga"], "correct_index": 1, "explanation": "Coherence fikrlar izchil va mantiqiy ketma-ketlikda berilishini anglatadi.", "topic": "Coherence and cohesion"},
            {"question": "Although bilan qaysi tuzilma to‘g‘ri?", "options": ["Although + subject + verb", "Although + verb-ing doim", "Although + noun only", "Although + because"], "correct_index": 0, "explanation": "Although dan keyin odatda ega va kesimdan iborat clause keladi.", "topic": "Complex sentences"},
            {"question": "Conclusion qismida nima qilish maʼqul?", "options": ["Mutlaqo yangi argument kiritish", "Asosiy pozitsiyani qayta aytib, fikrlarni yakunlash", "Introduction'ni aynan ko‘chirish", "Yangi savol berib tugatish"], "correct_index": 1, "explanation": "Conclusion asosiy pozitsiyani yangi so‘zlar bilan eslatib, argumentlarni yakunlaydi.", "topic": "Conclusion"},
        ],
    },
}


def get_assessment_questions(subject: str) -> list[str]:
    return [normalize_new_uzbek(q) for q in ASSESSMENT_QUESTIONS.get(subject, ASSESSMENT_QUESTIONS["english"])]


def get_demo_quiz(subject: str) -> dict:
    quiz = DEMO_QUIZZES.get(subject, DEMO_QUIZZES["english"])
    # Copy to avoid mutating the shared fixture.
    return {
        "title": normalize_new_uzbek(quiz["title"]),
        "questions": [
            {
                **q,
                "question": normalize_new_uzbek(q["question"]),
                "options": [normalize_new_uzbek(x) for x in q["options"]],
                "explanation": normalize_new_uzbek(q["explanation"]),
                "topic": normalize_new_uzbek(q["topic"]),
            }
            for q in quiz["questions"]
        ],
    }
