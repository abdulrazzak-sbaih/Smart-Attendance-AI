"""Local recognition, enrollment, privacy and the manual alternative."""

STRINGS = {
    "detection_single": (
        "1 face · {fps:.1f} detection FPS · {latency:.0f} ms processing",
        "وجه واحد · {fps:.1f} إطار/ث للكشف · {latency:.0f} مللي ثانية معالجة",
    ),
    "detection_track": (
        "Track {id} · Detection {confidence:.0%}",
        "المسار {id} · الكشف {confidence:.0%}",
    ),
    "bio_confirm": ("Confirm", "تأكيد"),
    "phase_five": ("Phase 5 · Local matching", "المرحلة ٥ · مطابقة محلية"),
    "camera_intro": (
        "Start the camera, then enable detection for quality guidance.",
        "شغّل الكاميرا ثم فعّل كشف الوجوه لإرشادات الجودة.",
    ),
    "camera_privacy": (
        "Live frames stay on this device. No photographs are saved. Identification "
        "requires separate authorization. No attendance is recorded.",
        "تبقى الإطارات على هذا الجهاز ولا تُحفظ صور. تحديد الهوية يتطلب تفويضاً "
        "منفصلاً. لا يُسجّل الحضور.",
    ),
    "about_detail": (
        "Version 0.5.0 · Native Qt Widgets · Phase 5 · Local matching",
        "الإصدار 0.5.0 · واجهة Qt أصلية · المرحلة ٥ · المطابقة المحلية",
    ),
    "consent_explanation": (
        "Explain local face matching, encrypted template retention, withdrawal and "
        "manual check-in before recording a choice. A new decision deletes any "
        "previous template. University approval and privacy review are separate "
        "requirements.",
        "اشرح المطابقة المحلية ومدة حفظ القالب المشفر والسحب والتحقق اليدوي قبل تسجيل "
        "القرار. أي قرار جديد يحذف القالب السابق. يلزم تفويض الجامعة ومراجعة الخصوصية "
        "بشكل منفصل.",
    ),
    "consent_valid": (
        "Current consent is valid for this policy. Deployment approval is checked separately.",
        "الموافقة سارية لهذه السياسة. يُتحقق من تفويض الجامعة بشكل مستقل.",
    ),
    "bio_controls": ("Biometric enrollment", "التسجيل الحيوي"),
    "bio_recognition": ("Enable recognition", "تفعيل التعرف"),
    "bio_manual": ("Manual check-in", "التحقق اليدوي"),
    "bio_manual_text": (
        "Use the course roster under Enrollments. An instructor can check the "
        "student's university ID privately and use the university’s existing manual "
        "attendance process. A camera, consent to biometrics and a face match are "
        "unnecessary. This app records no attendance.",
        "استخدم قائمة المسجلين في المقرر من صفحة التسجيلات. يتحقق المدرّس من البطاقة "
        "الجامعية على انفراد ويتبع إجراء الحضور اليدوي المعتمد. لا حاجة للكاميرا أو "
        "الموافقة الحيوية أو المطابقة. لا يسجل التطبيق الحضور.",
    ),
    "bio_open_roster": ("Open enrollments", "فتح التسجيلات"),
    "bio_off": ("Recognition off", "التعرف متوقف"),
    "bio_running": (
        "Recognition active · Only approved participants may enter the camera view.",
        "التعرف نشط · يُسمح فقط للمشاركين المصرّح لهم بدخول مجال الكاميرا.",
    ),
    "bio_confirm_recognition": (
        "Confirm university authorization and that everyone in view has agreed to "
        "local biometric processing. Keep bystanders outside the view. Results require "
        "human review and never record attendance.",
        "أكد تفويض الجامعة وموافقة جميع الموجودين في مجال الكاميرا على المعالجة "
        "الحيوية المحلية. أبعد غير المشاركين. تستلزم النتائج مراجعة بشرية ولا تسجل "
        "الحضور.",
    ),
    "bio_no_approval": (
        "Locked · A signed university authorization for this operator and installation "
        "is required.",
        "مقفل · يلزم تفويض جامعي موقّع لهذا المستخدم وهذا التثبيت.",
    ),
    "bio_no_validation": (
        "Locked · A validated, university-approved matching profile is required.",
        "مقفل · يلزم ملف مطابقة مختبر ومعتمد من الجامعة.",
    ),
    "bio_no_consent": (
        "An active student and explicit current consent for this policy are required.",
        "يجب أن يكون الطالب نشطاً ولديه موافقة صريحة سارية لهذه السياسة.",
    ),
    "bio_eligible": (
        "Consent and enrollment authorization verified.",
        "تم التحقق من الموافقة وتفويض التسجيل.",
    ),
    "bio_review": ("Review template", "مراجعة القالب"),
    "bio_enroll": ("Enroll next sample", "تسجيل العينة التالية"),
    "bio_capturing": ("Checking the next live sample…", "جارٍ فحص العينة المباشرة التالية…"),
    "bio_select": ("Select a student…", "اختر طالباً…"),
    "bio_enroll_hint": (
        "Include only the selected student. Check their ID, lighting and sharpness. A "
        "confirmed capture encrypts one template. Images are discarded.",
        "اجعل الطالب المحدد وحده في الإطار وتحقق من بطاقته والإضاءة والوضوح. بعد "
        "التأكيد يُشفّر قالب واحد وتُتلف الصور.",
    ),
    "bio_confirm_enroll": (
        "I checked this student’s ID and explicit consent. Enroll one fresh, "
        "quality-checked sample for {name}?",
        "تحققت من هوية الطالب وموافقته الصريحة. هل أسجّل عينة جديدة بعد فحص جودتها للطالب {name}؟",
    ),
    "bio_enrolled": (
        "Encrypted template enrolled. Recognition remains off.",
        "سُجّل القالب المشفر. لا يزال التعرف متوقفاً.",
    ),
    "bio_delete": ("Remove template", "حذف القالب"),
    "bio_confirm_delete": (
        "Delete the encrypted template for {name}? Consent history is preserved.",
        "هل تحذف القالب المشفر للطالب {name}؟ سيُحفظ سجل الموافقات.",
    ),
    "bio_deleted": ("Template removed.", "حُذف القالب."),
    "bio_no_template": ("No template on file.", "لا يوجد قالب مسجل."),
    "bio_info": (
        "Enrolled {when} UTC · SFace 2021dec · Consent #{grant} · Operator #{actor} · "
        "Approval {approval}",
        "التسجيل {when} بالتوقيت العالمي · SFace 2021dec · الموافقة {grant} · المستخدم "
        "{actor} · التفويض {approval}",
    ),
    "bio_exists": (
        "A template exists. Review or remove it before enrolling again.",
        "يوجد قالب مسجل. راجعه أو احذفه قبل إعادة التسجيل.",
    ),
    "bio_one_face": (
        "Enrollment needs exactly one detected face. Position the student alone and retry.",
        "يلزم كشف وجه واحد فقط. اجعل الطالب وحده في الإطار وأعد المحاولة.",
    ),
    "bio_quality": (
        "Sample rejected. Move closer, face the camera, improve lighting and hold still.",
        "رُفضت العينة. اقترب وواجه الكاميرا وحسّن الإضاءة واثبت.",
    ),
    "bio_need_detection": (
        "Start the camera and enable face detection first. Finish any current operation.",
        "شغّل الكاميرا وفعّل كشف الوجوه أولاً وأنهِ أي عملية جارية.",
    ),
    "bio_failed": (
        "Biometric processing stopped. Check the local setup and retry.",
        "توقفت المعالجة الحيوية. تحقق من الإعداد المحلي وحاول مجدداً.",
    ),
    "bio_key_error": (
        "Template protection failed. Check the original Windows profile and template integrity.",
        "فشلت حماية القالب. تحقق من ملف تعريف ويندوز الأصلي وسلامة القالب.",
    ),
    "bio_model_error": (
        "The local SFace model is missing, invalid or unavailable.",
        "نموذج SFace المحلي مفقود أو غير صالح أو غير متاح.",
    ),
    "bio_vector_error": ("Invalid sample. Processing stopped.", "عينة غير صالحة. توقفت المعالجة."),
    "bio_expired": (
        "The request expired or authorization changed. Start again.",
        "انتهى الطلب أو تغير التفويض. ابدأ مجدداً.",
    ),
    "bio_empty": (
        "No eligible enrolled templates. Recognition is off.",
        "لا توجد قوالب مسجلة مؤهلة. التعرف متوقف.",
    ),
    "bio_gallery_limit": (
        "The gallery exceeds the validated size. Recognition is off.",
        "عدد القوالب يتجاوز الحجم المختبر. التعرف متوقف.",
    ),
    "bio_unknown": ("Unknown", "غير معروف"),
    "bio_uncertain": ("Uncertain · manual review", "غير مؤكد · مراجعة يدوية"),
    "bio_recognized": ("Recognized", "تم التعرف"),
    "bio_latency": (
        "Matching {ms:.0f} ms · verify manually",
        "المطابقة {ms:.0f} مللي ثانية · تحقق يدوياً",
    ),
    "bio_label": ("Track {track} · {state}", "المسار {track} · {state}"),
    "bio_disabled_hint": (
        "Recognition is off by default. A signed approval and validated thresholds are required.",
        "التعرف متوقف افتراضياً. يلزم تفويض موقّع وعتبات تم التحقق منها.",
    ),
    "bio_cancel": ("Cancel capture", "إلغاء الالتقاط"),
    "bio_thresholds": (
        "Cosine ≥ {score:g} · minimum gap {margin:g} · {frames} consecutive samples",
        "جيب التمام ≥ {score:g} · أقل فارق {margin:g} · {frames} عينات متتالية",
    ),
}
