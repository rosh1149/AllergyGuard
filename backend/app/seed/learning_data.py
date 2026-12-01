"""Educational Food Label Learning Mode content (10 interactive modules).

Educational examples only: never used as real-world product verification.
"""

from __future__ import annotations

LEARNING_MODULES = [
    {
        "slug": "ingredient-lists",
        "order": 1,
        "difficulty": "beginner",
        "title_en": "1. Understanding Ingredient Lists",
        "title_mr": "१. घटकांची यादी समजून घेणे",
        "title_hi": "१. सामग्री सूची को समझना",
        "summary_en": "Ingredients are listed in descending order of weight at the time of manufacture. The first few items make up most of the product.",
        "summary_mr": "घटक त्यांच्या वजनाच्या उतरत्या क्रमाने दिलेले असतात. सुरुवातीचे घटक उत्पादनात सर्वाधिक असतात.",
        "summary_hi": "सामग्री उनके वजन के घटते क्रम में सूचीबद्ध होती है। शुरुआती घटक उत्पाद में सबसे अधिक होते हैं।",
        "sample_label": "Ingredients: Refined Wheat Flour (Maida) (54%), Sugar, Palm Oil, Milk Solids (4%), Raising Agents (500(ii)), Salt.",
        "highlights": [
            {"term": "Refined Wheat Flour (Maida) (54%)", "tag": "wheat / gluten", "note": "Primary ingredient by weight (54%) — contains wheat and gluten."},
            {"term": "Milk Solids (4%)", "tag": "milk", "note": "Even at 4%, milk solids are a confirmed dairy allergen."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "Which ingredient is present in the largest amount in this biscuit?",
                "options": ["Milk Solids", "Refined Wheat Flour (Maida)", "Salt"],
                "correct_index": 1,
                "explanation_en": "Ingredients are ordered by weight from highest to lowest.",
            }
        ],
    },
    {
        "slug": "alternative-names",
        "order": 2,
        "difficulty": "beginner",
        "title_en": "2. Recognizing Alternative Ingredient Names",
        "title_mr": "२. पर्यायी घटक नावे ओळखणे",
        "title_hi": "२. वैकल्पिक सामग्री नाम पहचानना",
        "summary_en": "Allergens often appear under technical, culinary, or regional names like casein, whey, arachis oil, or maida.",
        "summary_mr": "अॅलर्जी घटक अनेकदा केसिन, व्हे, अरॅचिस ऑइल किंवा मैदा अशा तांत्रिक किंवा प्रादेशिक नावांनी दिसतात.",
        "summary_hi": "एलर्जी तत्व अक्सर केसिन, व्हे, अराचिस ऑयल या मैदा जैसे तकनीकी या क्षेत्रीय नामों से लिखे होते हैं।",
        "sample_label": "Ingredients: Sugar, Cocoa Butter, Sodium Caseinate, Emulsifier (E322 - Soy), Arachis Oil.",
        "highlights": [
            {"term": "Sodium Caseinate", "tag": "milk", "note": "Derived from casein, a primary milk protein."},
            {"term": "E322 - Soy", "tag": "soy", "note": "E322 is lecithin; here the source is explicitly soy."},
            {"term": "Arachis Oil", "tag": "peanuts", "note": "Arachis is the botanical/alternative name for peanut."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "What allergen does 'Sodium Caseinate' indicate?",
                "options": ["Soy", "Milk", "Eggs"],
                "correct_index": 1,
                "explanation_en": "Caseinates are milk-protein derivatives.",
            }
        ],
    },
    {
        "slug": "allergen-declarations",
        "order": 3,
        "difficulty": "beginner",
        "title_en": "3. Understanding Allergen Declarations",
        "title_mr": "३. अॅलर्जी घोषणा (Allergen Advice) समजून घेणे",
        "title_hi": "३. एलर्जी घोषणा (Allergen Advice) समझना",
        "summary_en": "Many labels highlight allergens in bold or include an 'Allergy Advice' box, but not all regions bold every allergen.",
        "summary_mr": "अनेक लेबल्सवर अॅलर्जी घटक ठळक अक्षरात असतात, पण नेहमीच असे नसते—पूर्ण यादी नेहमी वाचा.",
        "summary_hi": "कई लेबल पर एलर्जी तत्व मोटे अक्षरों में होते हैं, लेकिन हमेशा ऐसा नहीं होता—पूरी सूची पढ़ें।",
        "sample_label": "Ingredients: Roasted Peanuts, Jaggery, Liquid Glucose. Allergen Advice: Contains Peanuts.",
        "highlights": [
            {"term": "Allergen Advice: Contains Peanuts", "tag": "peanuts", "note": "Explicit declaration confirming peanut presence."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "Should you rely ONLY on bold text without reading the full ingredient list?",
                "options": ["Yes, always", "No, read both the ingredient list and allergy advice"],
                "correct_index": 1,
                "explanation_en": "Formatting rules vary by country and older labels may omit bolding.",
            }
        ],
    },
    {
        "slug": "contains-statements",
        "order": 4,
        "difficulty": "beginner",
        "title_en": "4. Understanding 'Contains' Statements",
        "title_mr": "४. 'Contains' (समाविष्ट आहे) विधान समजून घेणे",
        "title_hi": "४. 'Contains' (शामिल है) कथन समझना",
        "summary_en": "'Contains: Milk, Wheat' means those allergens are intentionally part of the recipe.",
        "summary_mr": "'Contains: Milk, Wheat' म्हणजे हे घटक उत्पादनाच्या रेसिपीमध्ये जाणीवपूर्वक वापरलेले आहेत.",
        "summary_hi": "'Contains: Milk, Wheat' का अर्थ है कि ये तत्व जानबूझकर उत्पाद में मिलाए गए हैं।",
        "sample_label": "Contains: Milk, Wheat, Soy. Manufactured in India.",
        "highlights": [
            {"term": "Contains: Milk, Wheat, Soy", "tag": "milk / wheat / soy", "note": "Intentional ingredients — treated as PRESENT."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "Does 'Contains: Milk' mean cross-contact or an intentional ingredient?",
                "options": ["Intentional ingredient (PRESENT)", "Possible cross-contact only"],
                "correct_index": 0,
                "explanation_en": "'Contains' declares intentional ingredients; 'May contain' declares cross-contact.",
            }
        ],
    },
    {
        "slug": "may-contain",
        "order": 5,
        "difficulty": "intermediate",
        "title_en": "5. Understanding 'May Contain' Statements",
        "title_mr": "५. 'May Contain' (अल्प प्रमाणात असू शकते) विधान",
        "title_hi": "५. 'May Contain' (हो सकता है) कथन",
        "summary_en": "'May contain traces of nuts' is a precautionary statement indicating potential unintended cross-contact.",
        "summary_mr": "'May contain' म्हणजे उत्पादनात अनवधानाने क्रॉस-कॉन्टॅक्ट होण्याची शक्यता आहे.",
        "summary_hi": "'May contain' संभावित क्रॉस-कॉन्टैक्ट (अनचाहे संपर्क) की चेतावनी देता है।",
        "sample_label": "Ingredients: Oats, Honey, Sugar. May contain traces of tree nuts and peanuts.",
        "highlights": [
            {"term": "May contain traces of tree nuts and peanuts", "tag": "POSSIBLE_CROSS_CONTACT", "note": "AllergyGuard classifies this as POSSIBLE CROSS-CONTACT, never safe."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "How does AllergyGuard classify 'May contain traces of peanuts'?",
                "options": ["NOT LISTED", "POSSIBLE_CROSS_CONTACT", "PRESENT"],
                "correct_index": 1,
                "explanation_en": "Rule R2 maps precautionary statements to POSSIBLE_CROSS_CONTACT.",
            }
        ],
    },
    {
        "slug": "shared-facilities",
        "order": 6,
        "difficulty": "intermediate",
        "title_en": "6. Shared Manufacturing Facilities",
        "title_mr": "६. सामायिक उत्पादन कारखाने (Shared Facilities)",
        "title_hi": "६. साझा विनिर्माण सुविधाएं",
        "summary_en": "Statements like 'Processed in a facility that also handles tree nuts' indicate facility-level cross-contact risk.",
        "summary_mr": "एकाच कारखान्यात इतर अॅलर्जी घटक हाताळले जात असल्यास क्रॉस-कॉन्टॅक्टचा धोका असतो.",
        "summary_hi": "एक ही कारखाने में अन्य एलर्जी तत्वों के प्रसंस्करण से क्रॉस-कॉन्टैक्ट का जोखिम हो सकता है।",
        "sample_label": "Processed on shared equipment that also processes milk, soy, and tree nuts.",
        "highlights": [
            {"term": "shared equipment that also processes milk, soy, and tree nuts", "tag": "POSSIBLE_CROSS_CONTACT", "note": "Shared lines require extra caution."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "Is a 'shared equipment' statement voluntary or always printed on every pack?",
                "options": ["Always printed everywhere", "Precautionary labelling is often voluntary and varies by manufacturer"],
                "correct_index": 1,
                "explanation_en": "Precautionary allergen labelling (PAL) is not standardized everywhere; absence of PAL is not proof of zero cross-contact.",
            }
        ],
    },
    {
        "slug": "cross-contact",
        "order": 7,
        "difficulty": "intermediate",
        "title_en": "7. Understanding Cross-Contact in Kitchens",
        "title_mr": "७. स्वयंपाकघरातील क्रॉस-कॉन्टॅक्ट समजून घेणे",
        "title_hi": "७. रसोई में क्रॉस-कॉन्टैक्ट को समझना",
        "summary_en": "Cross-contact happens when an allergen transfers via shared fryers, wet grinders, ladles, or tawas—even if not in the recipe.",
        "summary_mr": "एकाच तेलात तळणे, सामायिक मिक्सर किंवा तव्यामुळे रेसिपीत नसलेला घटक अन्नात येऊ शकतो.",
        "summary_hi": "साझा कड़ाही, ग्राइंडर या तवे के कारण रेसिपी में न होने पर भी एलर्जी तत्व भोजन में आ सकता है।",
        "sample_label": "Kitchen note: Vegetable pakoras fried in the same oil used for paneer pakoras and wheat samosas.",
        "highlights": [
            {"term": "same oil used for paneer pakoras and wheat samosas", "tag": "milk / wheat cross-contact", "note": "Shared fryer transfers both milk (paneer) and wheat proteins."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "Does frying heat destroy peanut or milk allergens in shared oil?",
                "options": ["Yes, heat destroys them", "No, allergens remain active in shared oil"],
                "correct_index": 1,
                "explanation_en": "Cooking heat does not eliminate food allergen proteins.",
            }
        ],
    },
    {
        "slug": "incomplete-labels",
        "order": 8,
        "difficulty": "intermediate",
        "title_en": "8. Recognizing Incomplete Labels",
        "title_mr": "८. अपूर्ण लेबल्स ओळखणे",
        "title_hi": "८. अधूरे लेबल पहचानना",
        "summary_en": "Curved packets, cut-off text, or vague terms like 'spices' and 'etc.' mean the list is incomplete. AllergyGuard reports UNKNOWN, never safe.",
        "summary_mr": "कापलेले लेबल किंवा 'spices', 'etc.' असे शब्द असतील तर यादी अपूर्ण मानली जाते.",
        "summary_hi": "कटा हुआ लेबल या 'spices', 'etc.' जैसे शब्द सूची को अधूरा बनाते हैं।",
        "sample_label": "Ingredients: Rice flour, edible vegetable oil, spices, natural flavouring, etc...",
        "highlights": [
            {"term": "spices, natural flavouring, etc...", "tag": "UNKNOWN", "note": "Non-specific terms + 'etc...' block ruling out allergens."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "If a label ends with 'etc...' or cuts off, what should the result be?",
                "options": ["Not listed", "UNKNOWN (cannot rule out)"],
                "correct_index": 1,
                "explanation_en": "Incomplete lists always block NOT_LISTED_IN_VERIFIED_RECORDS.",
            }
        ],
    },
    {
        "slug": "ocr-mistakes",
        "order": 9,
        "difficulty": "advanced",
        "title_en": "9. Understanding OCR Mistakes",
        "title_mr": "९. फोटो वाचताना (OCR) होणाऱ्या चुका",
        "title_hi": "९. फोटो पढ़ने (OCR) में होने वाली गलतियां",
        "summary_en": "Camera glare or tilt can turn 'casein' into 'caseln' or 'egg' into 'eqq'. Always verify the extracted text against the physical pack.",
        "summary_mr": "चमक किंवा तिरप्या फोटोमुळे अक्षरे बदलू शकतात—नेहमी प्रत्यक्ष पॅकेट तपासा.",
        "summary_hi": "चमक या तिरछे फोटो से अक्षर बदल सकते हैं—हमेशा असली पैकेट से मिलान करें।",
        "sample_label": "OCR Read: Ingredients: Sugar, Caseln, Eqq white, Whev powder",
        "highlights": [
            {"term": "Caseln / Eqq white", "tag": "OCR correction", "note": "AllergyGuard corrects unambiguous OCR confusions (l/i, q/g) in the cautious direction."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "When OCR text has unreadable words, what does AllergyGuard do?",
                "options": ["Ignores them", "Keeps them as unresolved and refuses to claim absence"],
                "correct_index": 1,
                "explanation_en": "Unresolved text keeps the outcome UNKNOWN rather than risking a false negative.",
            }
        ],
    },
    {
        "slug": "indian-labels",
        "order": 10,
        "difficulty": "advanced",
        "title_en": "10. Reading Indian Food Product Labels",
        "title_mr": "१०. भारतीय खाद्यपदार्थ लेबल्स वाचणे (FSSAI)",
        "title_hi": "१०. भारतीय खाद्य लेबल पढ़ना (FSSAI)",
        "summary_en": "Indian packaged foods use FSSAI rules and local ingredient terms like maida, suji, besan, khoya, and compounded hing.",
        "summary_mr": "भारतीय पॅकेटवर मैदा, रवा, बेसन, खवा, हिंग अशी नावे असतात—त्यांचे मूळ स्रोत ओळखणे महत्त्वाचे आहे.",
        "summary_hi": "भारतीय पैकेट पर मैदा, सूजी, बेसन, खोया और हींग जैसे शब्द होते हैं—इनके स्रोत जानना ज़रूरी है।",
        "sample_label": "Ingredients: Besan (45%), Edible Vegetable Oil (Palmolein), Peanuts (12%), Rice Flour, Spices & Condiments (Chilli, Hing [Wheat Flour]).",
        "highlights": [
            {"term": "Besan (45%)", "tag": "chickpea (no peanut/wheat)", "note": "Gram flour itself is not wheat or peanut."},
            {"term": "Peanuts (12%)", "tag": "peanuts", "note": "Confirmed peanut allergen."},
            {"term": "Hing [Wheat Flour]", "tag": "wheat / gluten", "note": "Compounded hing declares wheat flour in brackets."},
        ],
        "quiz": [
            {
                "id": "q1",
                "question_en": "Why is 'Hing [Wheat Flour]' a wheat allergen even though pure hing resin is wheat-free?",
                "options": ["All spices contain wheat", "Commercial compounded hing uses wheat flour as a carrier"],
                "correct_index": 1,
                "explanation_en": "Compounded hing commonly blends resin with wheat flour (maida).",
            }
        ],
    },
]
