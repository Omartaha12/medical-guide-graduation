export interface BodySystemGroup {
  id: string;
  name_ar: string;
  name_en: string;
  symptoms: Array<{
    key: string;
    name_ar: string;
    name_en: string;
  }>;
}

export const BODY_SYSTEMS: BodySystemGroup[] = [
  {
    id: 'digestive',
    name_ar: 'الجهاز الهضمي والبطن',
    name_en: 'Digestive & Abdomen',
    symptoms: [
      { key: 'acidity', name_ar: 'حموضة وحرقان فم المعدة', name_en: 'Acidity & Heartburn' },
      { key: 'stomach_pain', name_ar: 'ألم وتقلصات في المعدة', name_en: 'Stomach Pain' },
      { key: 'abdominal_pain', name_ar: 'ألم في البطن', name_en: 'Abdominal Pain' },
      { key: 'abdominal_cramps', name_ar: 'تقلصات ومغص بالبطن', name_en: 'Abdominal Cramps' },
      { key: 'vomiting', name_ar: 'قيء وترجيع', name_en: 'Vomiting' },
      { key: 'nausea', name_ar: 'غثيان ورغبة في التقيؤ', name_en: 'Nausea' },
      { key: 'indigestion', name_ar: 'عسر هضم وشعور بالامتلاء', name_en: 'Indigestion' },
      { key: 'bloating', name_ar: 'انتفاخ وغازات بالبطن', name_en: 'Bloating' },
      { key: 'passage_of_gases', name_ar: 'كثرة خروج الغازات والريح', name_en: 'Gas Passage' },
      { key: 'constipation', name_ar: 'إمساك وصعوبة الإخراج', name_en: 'Constipation' },
      { key: 'diarrhoea', name_ar: 'إسهال متكرر', name_en: 'Diarrhea' },
      { key: 'bloody_stool', name_ar: 'دم مع البراز', name_en: 'Bloody Stool' },
      { key: 'pain_during_bowel_movements', name_ar: 'ألم أثناء التبرز', name_en: 'Pain During Bowel Movements' },
      { key: 'pain_in_anal_region', name_ar: 'ألم في الشرج (بواسير)', name_en: 'Anal Region Pain' },
      { key: 'irritation_in_anus', name_ar: 'حكة وحرقان بالشرج', name_en: 'Anal Irritation' },
      { key: 'distention_of_abdomen', name_ar: 'بروز وانتفاخ البطن', name_en: 'Abdominal Distension' },
      { key: 'stomach_bleeding', name_ar: 'نزيف معوي أو ترجيع بني', name_en: 'GI Bleeding' },
      { key: 'yellowing_of_eyes', name_ar: 'اصفرار بياض العين (يرقان)', name_en: 'Yellowing of Eyes' },
      { key: 'yellowish_skin', name_ar: 'اصفرار وشحوب الجلد', name_en: 'Yellowish Skin' },
    ]
  },
  {
    id: 'respiratory',
    name_ar: 'الجهاز التنفسي والصدر',
    name_en: 'Respiratory & Chest',
    symptoms: [
      { key: 'cough', name_ar: 'سعال وكحة مستمرة', name_en: 'Persistent Cough' },
      { key: 'phlegm', name_ar: 'بلغم مع السعال', name_en: 'Phlegm' },
      { key: 'breathlessness', name_ar: 'ضيق وصعوبة في التنفس', name_en: 'Shortness of Breath' },
      { key: 'chest_pain', name_ar: 'ألم وضغط بالصدر', name_en: 'Chest Pain' },
      { key: 'blood_in_sputum', name_ar: 'خروج دم مع البلغم', name_en: 'Blood in Sputum' },
      { key: 'mucoid_sputum', name_ar: 'بلغم لزج ومخاطي', name_en: 'Mucoid Sputum' },
      { key: 'rusty_sputum', name_ar: 'بلغم صدئ وبني اللون', name_en: 'Rusty Sputum' },
    ]
  },
  {
    id: 'neuro',
    name_ar: 'المخ والأعصاب والصداع',
    name_en: 'Neurology & Headache',
    symptoms: [
      { key: 'headache', name_ar: 'صداع وألم بالرأس', name_en: 'Headache' },
      { key: 'dizziness', name_ar: 'دوخة ودوار وعدم اتزان', name_en: 'Dizziness' },
      { key: 'spinning_movements', name_ar: 'دوار حركي والشعور بلف الغرفة', name_en: 'Vertigo' },
      { key: 'unsteadiness', name_ar: 'ترنح وصعوبة الحفاظ على التوازن', name_en: 'Unsteadiness' },
      { key: 'loss_of_balance', name_ar: 'فقدان التوازن والسقوط', name_en: 'Loss of Balance' },
      { key: 'weakness_of_one_body_side', name_ar: 'ضعف أو شلل في نصف الجسم', name_en: 'Unilateral Weakness' },
      { key: 'slurred_speech', name_ar: 'ثقل وصعوبة في نطق الكلام', name_en: 'Slurred Speech' },
      { key: 'altered_sensorium', name_ar: 'تشوش الوعي والارتباك', name_en: 'Altered Consciousness' },
      { key: 'lack_of_concentration', name_ar: 'تشتت وصعوبة في التركيز', name_en: 'Lack of Concentration' },
      { key: 'visual_disturbances', name_ar: 'اضطرابات بصرية وزغللة', name_en: 'Visual Disturbances' },
      { key: 'blurred_and_distorted_vision', name_ar: 'تشوش وازدواجية الرؤية', name_en: 'Blurred Vision' },
      { key: 'anxiety', name_ar: 'قلق وتوتر عصبي وخوف', name_en: 'Anxiety' },
      { key: 'restlessness', name_ar: 'تململ وقلق حركي', name_en: 'Restlessness' },
      { key: 'palpitations', name_ar: 'خفقان وتسارع ضربات القلب', name_en: 'Palpitations' },
    ]
  },
  {
    id: 'ent',
    name_ar: 'الأنف والأذن والحنجرة',
    name_en: 'Ear, Nose & Throat (ENT)',
    symptoms: [
      { key: 'sore_throat', name_ar: 'ألم والتهاب شديد بالحلق', name_en: 'Sore Throat' },
      { key: 'throat_irritation', name_ar: 'احتقان وحكة بالحلق', name_en: 'Throat Irritation' },
      { key: 'patches_in_throat', name_ar: 'صديد وبقع بيضاء على اللوزتين', name_en: 'Patches on Tonsils' },
      { key: 'difficulty_swallowing', name_ar: 'صعوبة وألم عند البلع', name_en: 'Difficulty Swallowing' },
      { key: 'ear_pain', name_ar: 'ألم شديد في الأذن', name_en: 'Ear Pain' },
      { key: 'runny_nose', name_ar: 'رشح وسيلان بالأنف', name_en: 'Runny Nose' },
      { key: 'congestion', name_ar: 'انسداد واحتقان الأنف', name_en: 'Nasal Congestion' },
      { key: 'continuous_sneezing', name_ar: 'عطس مستمر ومتكرر', name_en: 'Continuous Sneezing' },
      { key: 'sinus_pressure', name_ar: 'ضغط وألم الجيوب الأنفية بالجبهة', name_en: 'Sinus Pressure' },
      { key: 'loss_of_smell', name_ar: 'فقدان حاسة الشم', name_en: 'Loss of Smell' },
    ]
  },
  {
    id: 'ortho',
    name_ar: 'العظام والمفاصل والعمود الفقري',
    name_en: 'Musculoskeletal & Joints',
    symptoms: [
      { key: 'joint_pain', name_ar: 'ألم وتيبس بالمفاصل', name_en: 'Joint Pain' },
      { key: 'joint_redness', name_ar: 'احمرار وسخونة حول المفصل', name_en: 'Joint Redness' },
      { key: 'swelling_joints', name_ar: 'تورم وانتفاخ المفاصل', name_en: 'Swollen Joints' },
      { key: 'knee_pain', name_ar: 'ألم وخشونة بالركبة', name_en: 'Knee Pain' },
      { key: 'back_pain', name_ar: 'ألم أسفل الظهر', name_en: 'Lower Back Pain' },
      { key: 'neck_pain', name_ar: 'ألم وتيبس بالرقبة', name_en: 'Neck Pain' },
      { key: 'stiff_neck', name_ar: 'تصلب الرقبة وصعوبة ثنيها', name_en: 'Stiff Neck' },
      { key: 'hip_joint_pain', name_ar: 'ألم في مفصل الفخذ والحوض', name_en: 'Hip Joint Pain' },
      { key: 'movement_stiffness', name_ar: 'صعوبة وتيبس في الحركة صباحاً', name_en: 'Morning Stiffness' },
      { key: 'painful_walking', name_ar: 'ألم وصعوبة أثناء المشي', name_en: 'Painful Walking' },
      { key: 'muscle_pain', name_ar: 'ألم ووجع في العضلات', name_en: 'Muscle Aches' },
      { key: 'cramps', name_ar: 'تشنجات وتقلصات عضلية', name_en: 'Muscle Cramps' },
      { key: 'weakness_in_limbs', name_ar: 'ضعف ووهن في الأطراف', name_en: 'Weakness in Limbs' },
    ]
  },
  {
    id: 'derm',
    name_ar: 'الجلدية والطفح والحساسية',
    name_en: 'Dermatology & Skin',
    symptoms: [
      { key: 'skin_rash', name_ar: 'طفح جلدي واحمرار', name_en: 'Skin Rash' },
      { key: 'itching', name_ar: 'حكة وهرش جلدي', name_en: 'Itching' },
      { key: 'nodal_skin_eruptions', name_ar: 'حبوب ونتوءات عقدية', name_en: 'Skin Eruptions' },
      { key: 'pus_filled_pimples', name_ar: 'بثور وحبوب صديدية', name_en: 'Pus Pimples' },
      { key: 'blackheads', name_ar: 'رؤوس سوداء بالبشرة', name_en: 'Blackheads' },
      { key: 'blister', name_ar: 'فقاعات مائية بالجلد', name_en: 'Blisters' },
      { key: 'skin_peeling', name_ar: 'تقشر وتساقط قشور الجلد', name_en: 'Skin Peeling' },
      { key: 'silver_like_dusting', name_ar: 'قشور فضية متراكمة (صدفية)', name_en: 'Silver Scales' },
      { key: 'yellow_crust_ooze', name_ar: 'قشور صفراء عسلية (حصف)', name_en: 'Yellow Crusts' },
      { key: 'red_spots_over_body', name_ar: 'بقع حمراء منتشرة بالجسم', name_en: 'Red Spots' },
      { key: 'bruising', name_ar: 'كدمات دموية زرقاء بالجلد', name_en: 'Skin Bruising' },
    ]
  },
  {
    id: 'urinary',
    name_ar: 'المسالك البولية والكلى',
    name_en: 'Urology & Kidney',
    symptoms: [
      { key: 'burning_micturition', name_ar: 'حرقان وألم أثناء التبول', name_en: 'Burning Urination' },
      { key: 'bladder_discomfort', name_ar: 'انزعاج وضغط في المثانة', name_en: 'Bladder Discomfort' },
      { key: 'continuous_feel_of_urine', name_ar: 'شعور مستمر بالحاجة للتبول', name_en: 'Continuous Urge' },
      { key: 'polyuria', name_ar: 'كثرة التبول والتبول المتكرر', name_en: 'Frequent Urination' },
      { key: 'flank_pain', name_ar: 'مغص كلوي وألم حاد بالجنب والظهر', name_en: 'Renal Colic (Flank Pain)' },
      { key: 'dark_urine', name_ar: 'بول داكن مائل للون الشاي', name_en: 'Dark Urine' },
      { key: 'yellow_urine', name_ar: 'بول أصفر فاقع', name_en: 'Deep Yellow Urine' },
      { key: 'foul_smell_of_urine', name_ar: 'رائحة كريهة للبول', name_en: 'Foul-Smelling Urine' },
      { key: 'spotting_urination', name_ar: 'تنقيط في البول وصعوبة تدفق', name_en: 'Spotting Urination' },
    ]
  },
  {
    id: 'general',
    name_ar: 'أعراض عامة وحمى',
    name_en: 'General & Febrile',
    symptoms: [
      { key: 'high_fever', name_ar: 'حمى وسخونية عالية (> 38.5)', name_en: 'High Fever' },
      { key: 'mild_fever', name_ar: 'سخونية وحمى خفيفة', name_en: 'Mild Fever' },
      { key: 'chills', name_ar: 'قشعريرة ورعشة بالجسم', name_en: 'Chills' },
      { key: 'shivering', name_ar: 'رجفة واهتزاز من البرد', name_en: 'Shivering' },
      { key: 'sweating', name_ar: 'تعرق غزير مفاجئ', name_en: 'Profuse Sweating' },
      { key: 'fatigue', name_ar: 'تعب وإرهاق عام بالجسم', name_en: 'Fatigue' },
      { key: 'malaise', name_ar: 'وعكة صحية وتكسير في الجسم', name_en: 'General Malaise' },
      { key: 'lethargy', name_ar: 'خمول ونعاس مستمر', name_en: 'Lethargy' },
      { key: 'pale_skin', name_ar: 'شحوب واصفرار الوجه (أنيميا)', name_en: 'Pale Skin' },
      { key: 'weight_loss', name_ar: 'فقدان ونقصان سريع في الوزن', name_en: 'Weight Loss' },
      { key: 'weight_gain', name_ar: 'زيادة غير مبررة في الوزن', name_en: 'Weight Gain' },
      { key: 'loss_of_appetite', name_ar: 'فقدان تام للشهية', name_en: 'Loss of Appetite' },
      { key: 'excessive_hunger', name_ar: 'جوع شديد ومستمر', name_en: 'Excessive Hunger' },
      { key: 'swelled_lymph_nodes', name_ar: 'تورم الغدد اللمفاوية بالرقبة', name_en: 'Swollen Lymph Nodes' },
      { key: 'swollen_legs', name_ar: 'تورم الساقين والقدمين', name_en: 'Swollen Legs' },
      { key: 'eye_redness', name_ar: 'احمرار والتهاب العينين', name_en: 'Eye Redness' },
    ]
  }
];
