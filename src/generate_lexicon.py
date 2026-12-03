"""
src/generate_lexicon.py  -  Builds Comprehensive 131-Symptom Lexicon
=====================================================================
Maps each of the 131 dataset symptoms to:
  - English clinical terms & common expressions
  - Modern Standard Arabic (الفصحى)
  - Egyptian Dialect expressions (العامية المصرية)

Saves to: data/processed/symptom_lexicon.csv
"""

import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_LEXICON = os.path.join(ROOT, "data", "processed", "symptom_lexicon.csv")

# Complete dictionary for all 131 symptoms
# format: symptom: [list of English and Arabic trigger phrases]
SYMPTOM_MAP = {
    'abdominal_pain': ['abdominal pain', 'stomach ache', 'belly pain', 'pain in abdomen', 'الم في البطن', 'الم بالبطن', 'وجع في بطني', 'وجع بطن', 'مغص', 'مغص في بطني'],
    'abnormal_menstruation': ['abnormal menstruation', 'irregular period', 'heavy bleeding period', 'menstrual irregularities', 'اضطراب الدورة الشهرية', 'دورة غير منتظمة', 'الدورة مش منتظمة', 'نزيف الدورة', 'لخبطة في الدورة'],
    'acidity': ['acidity', 'heartburn', 'acid reflux', 'sour stomach', 'حموضة', 'حرقان في المعدة', 'حرقان في فم المعدة', 'حموضة في المعدة', 'حرقان في صدري بعد الاكل'],
    'acute_liver_failure': ['acute liver failure', 'liver failure', 'hepatic failure', 'فشل كبدي حاد', 'قصور حاد في الكبد', 'تدهور وظائف الكبد', 'فشل في الكبد'],
    'altered_sensorium': ['altered sensorium', 'confusion', 'disorientation', 'delirium', 'تشوش في الوعي', 'ارتباك ذهني', 'هذيان', 'مش مركز ومش داري', 'تايه ومش مستوعب'],
    'anxiety': ['anxiety', 'nervousness', 'panic attack', 'apprehension', 'قلق', 'توتر عصبي', 'نوبة هلع', 'قلقان ومتوتر', 'خوف وتوتر شديد'],
    'back_pain': ['back pain', 'lower back pain', 'backache', 'الم الظهر', 'الم في الظهر', 'وجع في ضهري', 'وجع ضهر', 'الم اسفل الظهر'],
    'belly_pain': ['belly pain', 'lower stomach pain', 'gut pain', 'الم في البطن', 'وجع البطن', 'الم في بطني من تحت', 'كركبة ووجع في بطني'],
    'blackheads': ['blackheads', 'comedones', 'رؤوس سوداء', 'الرؤوس السوداء', 'بثور سوداء', 'نقط سودا في وشي', 'حبوب برؤوس سودا'],
    'bladder_discomfort': ['bladder discomfort', 'pain in bladder', 'uncomfortable bladder', 'انزعاج في المثانة', 'الم في المثانة', 'الم فوق العانة', 'وجع في مكان المثانة'],
    'blister': ['blister', 'skin blisters', 'fluid filled blister', 'فقاعات جلدية', 'بثور مائية', 'فقاقيع في الجلد', 'فقاعة مية في الجلد'],
    'blood_in_sputum': ['blood in sputum', 'coughing blood', 'hemoptysis', 'bloody phlegm', 'دم في البلغم', 'خروج دم مع البلغم', 'سعال مع دم', 'بكح دم', 'بلغم فيه دم'],
    'bloody_stool': ['bloody stool', 'blood in stool', 'rectal bleeding', 'melena', 'دم في البراز', 'براز مدمم', 'خروج دم مع البراز', 'دم مع الحمام', 'براز اسود مدمم'],
    'blurred_and_distorted_vision': ['blurred vision', 'distorted vision', 'fuzzy eyesight', 'blurry sight', 'تشوش الرؤية', 'زغللة في العين', 'عدم وضوح الرؤية', 'عيني مزغللة', 'مش شايف كويس', 'زغللة'],
    'breathlessness': ['breathlessness', 'shortness of breath', 'dyspnea', 'difficulty breathing', 'ضيق في التنفس', 'صعوبة التنفس', 'مش قادر اتنفس', 'نفسي مقطوع', 'كرشة نفس', 'نهجان'],
    'brittle_nails': ['brittle nails', 'cracking nails', 'ضعف الاظافر', 'تكسر الاظافر', 'ظوافري بتتكسر', 'اظافر هشة'],
    'bruising': ['bruising', 'ecchymosis', 'skin bruises', 'كدمات', 'بقع زرقاء في الجسم', 'كدمات في الجلد', 'جسمي مزرق', 'بقع زرقا بدون سبب'],
    'burning_micturition': ['burning micturition', 'burning urination', 'pain when peeing', 'dysuria', 'حرقان في البول', 'حرقة اثناء التبول', 'الم عند التبول', 'البول بيحرقني', 'حرقان بول'],
    'chest_pain': ['chest pain', 'pain in chest', 'tightness in chest', 'angina', 'الم في الصدر', 'وجع في صدري', 'نغزة في صدري', 'ثقل في الصدر', 'الم جامد في صدري'],
    'chills': ['chills', 'feeling chilly', 'rigors', 'قشعريرة', 'ارتعاد', 'رعشة من البرد', 'بردان وبترعش', 'قشعريرة في جسمي'],
    'cold_hands_and_feets': ['cold hands and feet', 'freezing feet', 'برودة اليدين والقدمين', 'برودة في الاطراف', 'ايديا ورجليا سقعانين', 'اطرافي مثلجة'],
    'coma': ['coma', 'unconscious state', 'غيبوبة', 'فقدان كامل للوعي', 'دخل في غيبوبة'],
    'congestion': ['congestion', 'nasal congestion', 'stuffy nose', 'احتقان الانف', 'انسداد الانف', 'مناخيري مسدودة', 'احتقان في مناخيري'],
    'constipation': ['constipation', 'hard stools', 'difficulty passing stool', 'امساك', 'عسر الهضم والامساك', 'عندي امساك', 'مش عارف اعمل حمام', 'معدتي ممسوكة'],
    'continuous_feel_of_urine': ['continuous feel of urine', 'urinary urgency', 'feeling to urinate always', 'الحاجة المستمرة للتبول', 'الشعور الدائم بالتبول', 'حاسس اني عايز ادخل الحمام علطول'],
    'continuous_sneezing': ['continuous sneezing', 'frequent sneezing', 'sneezing non stop', 'عطس مستمر', 'عطاس متواصل', 'بعطس علطول', 'عطس كتير ورا بعض'],
    'cough': ['cough', 'coughing', 'dry cough', 'wet cough', 'سعال', 'كحة', 'كحة مستمرة', 'بكح كتير', 'سعال جاف'],
    'cramps': ['cramps', 'muscle cramps', 'stomach cramps', 'تقلصات', 'تشنجات عضلية', 'مغص شديد', 'تقلصات في العضلات', 'شد عضلي'],
    'dark_urine': ['dark urine', 'brown urine', 'tea colored urine', 'بول داكن', 'تغير لون البول الى داكن', 'البول لونه غامق زي الشاي', 'بولي بني غامق'],
    'dehydration': ['dehydration', 'parched throat', 'extreme thirst', 'جفاف', 'نقص السوائل', 'حاسس بريقي ناشف وجفاف', 'جفاف شديد'],
    'depression': ['depression', 'feeling depressed', 'hopelessness', 'حزن شديد', 'شعور بالاكتئاب', 'اكتئاب', 'فقدان الشغف والحزن', 'حاسس بيأس واكتئاب'],
    'diarrhoea': ['diarrhoea', 'diarrhea', 'loose stools', 'watery stool', 'اسهال', 'براز مائي', 'عندي اسهال', 'اسهال مستمر', 'بطني سايبة'],
    'dischromic_patches': ['dischromic patches', 'skin discoloration', 'uneven skin tone', 'بقع متغيرة اللون في الجلد', 'تصبغات جلدية', 'بقع غريبة في جلدي', 'تغير لون الجلد'],
    'distention_of_abdomen': ['distention of abdomen', 'abdominal distension', 'bloated abdomen', 'انتفاخ البطن', 'كبر حجم البطن', 'بطني منفوخة جدا', 'انتفاخ شديد في بطني'],
    'dizziness': ['dizziness', 'lightheadedness', 'feeling faint', 'دوخة', 'دوار', 'حاسس بدوخة', 'دايخ ومش قادر اقف', 'دوخة شديدة'],
    'drying_and_tingling_lips': ['drying and tingling lips', 'chapped tingly lips', 'جفاف وتنميل الشفاه', 'تنميل في الشفايف', 'شفايفي منملة وناشفة'],
    'enlarged_thyroid': ['enlarged thyroid', 'goitre', 'goiter', 'neck swelling thyroid', 'تضخم الغدة الدرقية', 'ورم في اسفل الرقبة', 'تضخم في رقبتي عند الغدة'],
    'excessive_hunger': ['excessive hunger', 'polyphagia', 'always hungry', 'جوع مفرط', 'الشعور الدائم بالجوع', 'جعان علطول وبشراهة', 'بجوع بشكل غير طبيعي'],
    'extra_marital_contacts': ['extra marital contacts', 'unprotected sexual contact', 'علاقات جنسية غير آمنة', 'اتصال جنسي'],
    'family_history': ['family history', 'hereditary condition', 'تاريخ عائلي للمرض', 'وراثة في العيلة', 'المرض موجود في العيلة'],
    'fast_heart_rate': ['fast heart rate', 'tachycardia', 'rapid pulse', 'تسارع ضربات القلب', 'دقات قلب سريعة', 'قلبي بيدق بسرعة', 'ضربات قلبي سريعة جدا'],
    'fatigue': ['fatigue', 'tiredness', 'exhaustion', 'feeling exhausted', 'تعب', 'ارهاق', 'خمول', 'تعبان جدا', 'حاسس بارهاق ومش قادر اتحرك', 'جسمي مهدود'],
    'fluid_overload': ['fluid overload', 'water retention', 'hypervolemia', 'احتباس السوائل', 'تجمع السوائل في الجسم', 'جسمي معبي مية'],
    'foul_smell_of_urine': ['foul smell of urine', 'smelly urine', 'strong odor urine', 'رائحة كريهة للبول', 'تغير رائحة البول', 'ريحة البول وحشة جدا', 'بول ريحته كريهة'],
    'headache': ['headache', 'head pain', 'migraine pain', 'صداع', 'الم في الرأس', 'وجع في دماغي', 'صداع جامد', 'دماغي بتوجعني'],
    'high_fever': ['high fever', 'high temperature', 'fever', 'pyrexia', 'حمى شديدة', 'سخونة عالية', 'ارتفاع درجة الحرارة', 'سخونية شديدة', 'حرارتي عالية', 'جسمي مولع نار'],
    'hip_joint_pain': ['hip joint pain', 'pain in hip', 'الم مفصل الفخذ', 'الم في الورك', 'وجع في مفصل الفخذ', 'مفصل فخذي بيوجعني'],
    'history_of_alcohol_consumption': ['history of alcohol consumption', 'alcohol drinking', 'شرب الكحوليات', 'تناول الكحول'],
    'increased_appetite': ['increased appetite', 'eating much more', 'زيادة الشهية', 'شهية مفتوحة جدا', 'باكل كتير بزيادة'],
    'indigestion': ['indigestion', 'dyspepsia', 'upset stomach', 'عسر هضم', 'سوء هضم', 'عندي عسر هضم', 'الاكل واقف في معدتي مش بيهضم'],
    'inflammatory_nails': ['inflammatory nails', 'nail inflammation', 'paronychia', 'التهاب الاظافر', 'احمرار وتورم حول الظفر', 'التهاب في داير الظفر'],
    'internal_itching': ['internal itching', 'deep itching sensation', 'حكة داخلية', 'حكة داخل الجسم', 'حاسس بهرش من جوة'],
    'irregular_sugar_level': ['irregular sugar level', 'unstable blood sugar', 'fluctuating glucose', 'عدم انتظام مستوى السكر', 'لخبطة في السكر', 'السكر بيعلى ويوطى', 'تذبذب السكر'],
    'irritability': ['irritability', 'easily annoyed', 'short tempered', 'عصبية', 'سرعة الانفعال', 'متنرفز ومش طايق كلمة', 'متعصب على طول'],
    'irritation_in_anus': ['irritation in anus', 'itching in anus', 'pruritus ani', 'حكة في فتحة الشرج', 'تهيج الشرج', 'هرش وحرقان في الشرج'],
    'itching': ['itching', 'itchy skin', 'pruritus', 'scratching skin', 'حكة', 'هرش', 'حكة في الجلد', 'جلدي بياكلني', 'عايز اهرش في جلدي', 'هرش في جسمي'],
    'joint_pain': ['joint pain', 'arthralgia', 'pain in joints', 'الم المفاصل', 'الم في المفاصل', 'وجع في المفاصل', 'مفاصلي بتوجعني', 'تعب في المفصل'],
    'knee_pain': ['knee pain', 'pain in knee', 'الم في الركبة', 'الم الركبة', 'ركبتي بتوجعني', 'وجع في ركبي', 'خشونة في الركبة'],
    'lack_of_concentration': ['lack of concentration', 'poor focus', 'brain fog', 'ضعف التركيز', 'عدم القدرة على التركيز', 'مش عارف اركز', 'تشتت وانعدام تركيز'],
    'lethargy': ['lethargy', 'sluggishness', 'lack of energy', 'كسل', 'خمول شديد', 'بلادة وخمول', 'حاسس بكسل ومش قادر اقوم'],
    'loss_of_appetite': ['loss of appetite', 'anorexia', 'not feeling hungry', 'فقدان الشهية', 'انسداد الشهية', 'نفسي مسدودة عن الاكل', 'مش طايق الاكل', 'مليش نفس اكل'],
    'loss_of_balance': ['loss of balance', 'unsteadiness when walking', 'فقدان التوازن', 'اختلال التوازن', 'مش عارف اتوازن وانا ماشي', 'بفقد توازني وبقع'],
    'loss_of_smell': ['loss of smell', 'anosmia', 'cannot smell', 'فقدان حاسة الشم', 'مش شامم حاجة', 'حاسة الشم راحت'],
    'malaise': ['malaise', 'general body discomfort', 'uneasiness', 'وعكة صحية', 'تعب عام في الجسم', 'حاسس بكسل ووعكة عامة', 'جسمي مكسر'],
    'mild_fever': ['mild fever', 'low grade fever', 'warm body', 'حمى خفيفة', 'سخونة بسيطة', 'حرارتي دافية شوية', 'سخونية خفيفة'],
    'mood_swings': ['mood swings', 'rapid mood changes', 'تقلب المزاج', 'تقلبات مزاجية', 'مزاجي متقلب', 'ساعة مبسوط وساعة متنكد'],
    'movement_stiffness': ['movement stiffness', 'stiff motion', 'صعوبة في الحركة', 'تصلب الحركة', 'حاسس بتيبس وانا بتحرك', 'حركتي تقيلة'],
    'mucoid_sputum': ['mucoid sputum', 'thick mucous phlegm', 'بلغم مخاطي', 'بلغم سميك لزج', 'بطلع بلغم زي المخاط'],
    'muscle_pain': ['muscle pain', 'myalgia', 'body muscle ache', 'الم العضلات', 'الم في العضلات', 'عضلاتي بتوجعني', 'وجع في عضلات جسمي', 'جسمي مكسر وعضلاتي واجعاني'],
    'muscle_wasting': ['muscle wasting', 'muscle atrophy', 'ضمور العضلات', 'نقص حجم العضلات', 'عضلاتي صغرت وضعفت'],
    'muscle_weakness': ['muscle weakness', 'weak muscles', 'asthenia', 'ضعف العضلات', 'وهن عضلي', 'عضلاتي سايبة وضعيفة', 'مش قادر اشيل حاجة بعصبي'],
    'nausea': ['nausea', 'feeling sick', 'feeling nauseous', 'غثيان', 'غممان نفس', 'حاسس اني هرجع', 'لوعة في الكبد', 'نفسي غامة عليا'],
    'neck_pain': ['neck pain', 'stiff neck ache', 'الم في الرقبة', 'الم الرقبة', 'رقبتي بتوجعني', 'وجع في رقبتي'],
    'nodal_skin_eruptions': ['nodal skin eruptions', 'nodules on skin', 'طفح جلدي عقيدي', 'حبوب متكتلة في الجلد', 'عقد تحت الجلد'],
    'obesity': ['obesity', 'overweight', 'excessive fat', 'سمنة مفرطة', 'زيادة الوزن', 'سمنة', 'وزني زايد جدا وبكرش'],
    'pain_behind_the_eyes': ['pain behind the eyes', 'retro orbital pain', 'الم خلف العينين', 'وجع ورا عيني', 'حاسس بالم جامد ورا عينيا'],
    'pain_during_bowel_movements': ['pain during bowel movements', 'painful defecation', 'الم اثناء التبرز', 'وجع وقت الحمام', 'الم شديد عند التبرز'],
    'pain_in_anal_region': ['pain in anal region', 'rectal pain', 'anal ache', 'الم في منطقة الشرج', 'الم الشرج', 'وجع في فتحة الشرج'],
    'painful_walking': ['painful walking', 'limping due to pain', 'صعوبة والم اثناء المشي', 'مش قادر ادوس على رجلي', 'الم مع المشي'],
    'palpitations': ['palpitations', 'heart fluttering', 'bounding pulse', 'خفقان القلب', 'رفرفة في القلب', 'حاسس بنبض قلبي بيرفرف', 'دقات قلبي محسوسة بقوة'],
    'passage_of_gases': ['passage of gases', 'flatulence', 'gas bloating', 'خروج غازات', 'غازات كثيرة', 'انتفاخ وغازات في البطن', 'عندي غازات وريح كتير'],
    'patches_in_throat': ['patches in throat', 'throat white spots', 'بقع في الحلق', 'بقع بيضاء في الزور', 'صديد على اللوز والحلق'],
    'phlegm': ['phlegm', 'sputum', 'mucus in throat', 'بلغم', 'بصاق', 'عندي بلغم في صدري', 'بلغم كتير مع الكحة'],
    'polyuria': ['polyuria', 'excessive urination', 'peeing too much', 'تبول مفرط', 'كثرة التبول', 'بدخل الحمام اتبول كتير جدا', 'بتبول كميات كبيرة'],
    'prominent_veins_on_calf': ['prominent veins on calf', 'varicose veins calf', 'عروق بارزة في الساق', 'دوالي الساقين', 'عروق زرقا بارزة في رجلي من ورا'],
    'puffy_face_and_eyes': ['puffy face and eyes', 'facial swelling', 'انتفاخ الوجه والعينين', 'تورم في الوجه', 'وشي وعينيا وارمين', 'صحيت وشي منفخ'],
    'pus_filled_pimples': ['pus filled pimples', 'pustules', 'pimples with pus', 'حبوب تحتوي على صديد', 'بثور صديدية', 'حبوب فيها مدة وصديد', 'حب الشباب الصديدي'],
    'receiving_blood_transfusion': ['receiving blood transfusion', 'blood transfusion history', 'نقل دم', 'اخذت اكياس دم', 'عملت نقل دم'],
    'receiving_unsterile_injections': ['receiving unsterile injections', 'contaminated needle', 'حقن غير معقمة', 'اخذ حقن ملوثة', 'حقن مش نظيفة'],
    'red_sore_around_nose': ['red sore around nose', 'nasal sores', 'قروح حمراء حول الانف', 'جروح وحبوب حوالين المناخير'],
    'red_spots_over_body': ['red spots over body', 'petechiae', 'red skin spots', 'بقع حمراء في الجسم', 'نقط حمراء على الجلد', 'حبوب وبقع حمرا في جسمي كله'],
    'redness_of_eyes': ['redness of eyes', 'bloodshot eyes', 'pink eye', 'احمرار العينين', 'عين حمراء', 'عيني محمرة جدا', 'احمرار في عيني'],
    'restlessness': ['restlessness', 'agitation', 'cannot sit still', 'تململ', 'عدم استقرار', 'قلقان ومش عارف اقعد في مكان', 'فرك وتململ'],
    'runny_nose': ['runny nose', 'rhinorrhea', 'nasal drip', 'سيلان الانف', 'رشح', 'زكام', 'مناخيري بتسيل', 'عندي رشح وزكام'],
    'rusty_sputum': ['rusty sputum', 'prune juice sputum', 'بلغم بلون الصدأ', 'بلغم لونه بني مصدي'],
    'scurring': ['scurring', 'skin scaling', 'scabbing', 'تقشر الجلد', 'قشور جلدية', 'جلدي بيعمل قشور'],
    'shivering': ['shivering', 'trembling from cold', 'ارتجاف', 'رعشة', 'بترعش من البرد', 'جسمي بينتفض'],
    'silver_like_dusting': ['silver like dusting', 'silvery scales psoriasis', 'قشور فضية على الجلد', 'طبقة فضية في جلدي'],
    'sinus_pressure': ['sinus pressure', 'sinus pain', 'ضغط في الجيوب الانفية', 'الم في الجيوب الانفية', 'وجع وضغط في وشي وجيوبي الانفية'],
    'skin_peeling': ['skin peeling', 'desquamation', 'peeling skin', 'تقشر الجلد', 'الجلد بيتقشر', 'جلدي بيقشر وبيتسلخ'],
    'skin_rash': ['skin rash', 'erythema', 'rash on skin', 'طفح جلدي', 'بقع وطفح في جلدي', 'حبوب وطفح جلدي'],
    'slurred_speech': ['slurred speech', 'difficulty speaking clearly', 'ثقل في اللسان', 'صعوبة في الكلام', 'لساني تقيل ومش عارف انطق كويس', 'كلامي مش طالع مفهوم'],
    'small_dents_in_nails': ['small dents in nails', 'nail pitting', 'نقر في الاظافر', 'حفر صغيرة في الظوافر'],
    'spinning_movements': ['spinning movements', 'room spinning vertigo', 'احساس بدوران المكان', 'الاوضة بتلف بيا', 'حاسس بدوخة والدنيا بتلف حوليا'],
    'spotting_urination': ['spotting urination', 'dribbling urine', 'تنقيط البول', 'نزول قطرات بول', 'البول بينقط بعد الحمام'],
    'stiff_neck': ['stiff neck', 'nuchal rigidity', 'تصلب الرقبة', 'تيبس الرقبة', 'مش عارف احرك رقبتي', 'رقبتي متخشبة'],
    'stomach_bleeding': ['stomach bleeding', 'bleeding in stomach', 'نزيف في المعدة', 'نزيف معوي', 'دم في المعدة'],
    'stomach_pain': ['stomach pain', 'gastric pain', 'stomach ache', 'الم في المعدة', 'وجع في المعدة', 'الم فم المعدة', 'معدتي بتوجعني'],
    'sunken_eyes': ['sunken eyes', 'hollow eyes', 'غور العينين', 'عيون غائرة', 'عينيا داخلة لجوة من التعب'],
    'sweating': ['sweating', 'excessive sweating', 'diaphoresis', 'تعرق مفرط', 'عرق غزير', 'بعرق كتير جدا', 'عرقان ومولع'],
    'swelled_lymph_nodes': ['swelled lymph nodes', 'lymphadenopathy', 'تضخم الغدد الليمفاوية', 'تورم في حيل الرقبة', 'عقد وارمة في رقبتي وتحت باطي'],
    'swelling_joints': ['swelling joints', 'swollen joints', 'joint effusion', 'تورم المفاصل', 'مفاصلي وارمة', 'انتفاخ وتورم في المفصل'],
    'swelling_of_stomach': ['swelling of stomach', 'abdominal swelling', 'تورم البطن', 'انتفاخ تجويف البطن', 'بطني ورمت وكبرت'],
    'swollen_blood_vessels': ['swollen blood vessels', 'engorged veins', 'تورم الاوعية الدموية', 'عروق منتفخة في الجلد'],
    'swollen_extremeties': ['swollen extremeties', 'swollen hands and feet', 'تورم الاطراف', 'ايديا ورجليا وارمين', 'اطرافي منفوخة'],
    'swollen_legs': ['swollen legs', 'leg edema', 'swollen ankles', 'تورم الساقين', 'ورم في الرجلين', 'رجليا وارمة من تحت', 'كعب رجلي ورم'],
    'throat_irritation': ['throat irritation', 'scratchy throat', 'sore throat', 'تهيج الحلق', 'احتقان الحلق', 'زوري بيحرقني وواجعني', 'حرقان في زوري'],
    'toxic_look_(typhos)': ['toxic look (typhos)', 'toxic appearance', 'مظهر تسممي شديد', 'ملامح شاحبة وتسممية من التعب'],
    'ulcers_on_tongue': ['ulcers on tongue', 'canker sores tongue', 'قروح في اللسان', 'تقرحات اللسان', 'حبوب بيضا بتوجع في لساني', 'قرحة في لساني'],
    'unsteadiness': ['unsteadiness', 'ataxia', 'wobbly walking', 'عدم اتزان', 'ترنح اثناء الوقوف والمشي', 'مش متزن وبترنح'],
    'visual_disturbances': ['visual disturbances', 'flashes of light', 'scotoma', 'اضطرابات بصرية', 'رؤية فلاشات او هالات', 'خيالات ومشاكل في النظر'],
    'vomiting': ['vomiting', 'throwing up', 'emesis', 'تقيؤ', 'قيء', 'استفراغ', 'برجع', 'ترجيع', 'استفرغت كذا مرة'],
    'watering_from_eyes': ['watering from eyes', 'tearing eyes', 'epiphora', 'ادماع العينين', 'افرازات دموع مستمرة', 'عيني بتدمع علطول'],
    'weakness_in_limbs': ['weakness in limbs', 'weak arms and legs', 'ضعف في الاطراف', 'ثقل في الذراعين والرجلين', 'مش قادر احرك دراعاتي ورجليا'],
    'weakness_of_one_body_side': ['weakness of one body side', 'hemiparesis', 'one sided paralysis', 'ضعف في جانب واحد من الجسم', 'ثقل في نصف الجسم', 'جنب كامل من جسمي خادر ومش حاسس بيه'],
    'weight_gain': ['weight gain', 'unexplained weight gain', 'زيادة الوزن', 'تخن مفاجئ', 'وزني بيزيد بدون سبب'],
    'weight_loss': ['weight loss', 'unexplained weight loss', 'فقدان الوزن', 'خسسان ملحوظ', 'خسيت كتير فجأة', 'وزني بينزل بسرعة'],
    'yellow_crust_ooze': ['yellow crust ooze', 'honey colored crusts', 'قشور صفراء مع سائل', 'قشور عسلية بتنزل مية'],
    'yellow_urine': ['yellow urine', 'deep yellow urine', 'بول اصفر داكن', 'البول اصفر فاقع', 'بولي اصفر غامق'],
    'yellowing_of_eyes': ['yellowing of eyes', 'icterus', 'yellow sclera', 'اصفرار العينين', 'بياض العين اصفر', 'عينيا مفرة زي الليمون', 'صفار في العين'],
    'yellowish_skin': ['yellowish skin', 'jaundice skin', 'اصفرار الجلد', 'تغير لون الجلد للاصفر', 'وشي وجلدي مفرين', 'صفار في الجلد']
}


def main():
    rows = []
    for symptom, phrases in SYMPTOM_MAP.items():
        for phrase in phrases:
            # normalize phrase for clean storage
            p_clean = phrase.strip().lower()
            if p_clean:
                rows.append({"symptom": symptom, "phrase": p_clean})

    df_lex = pd.DataFrame(rows).drop_duplicates()
    df_lex.to_csv(OUT_LEXICON, index=False, encoding="utf-8-sig")
    print(f"[OK] Created symptom lexicon with {len(df_lex)} phrase mappings across {len(SYMPTOM_MAP)} symptoms.")
    print(f"     Saved to: {OUT_LEXICON}")


if __name__ == "__main__":
    main()
