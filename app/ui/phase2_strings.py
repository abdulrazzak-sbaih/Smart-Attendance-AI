"""English/Arabic catalog additions for authentication and university management."""

STRINGS = {
    "revoke_sessions": ("Revoke sessions", "إلغاء الجلسات"),
    "confirm_revoke": (
        "Sign this account out of all application instances? The account can sign in again.",
        "هل تريد تسجيل خروج هذا الحساب من جميع نسخ التطبيق؟ يمكنه تسجيل الدخول مجدداً.",
    ),
    "attendance_purpose": (
        "Face matching for classroom attendance",
        "مطابقة الوجه لحضور المحاضرات",
    ),
    "display_updated": ("Display updated for this session.", "تم تحديث العرض لهذه الجلسة."),
    "assigned_instructor": (
        "Reassign this instructor's courses before changing the account role.",
        "أعد تعيين مقررات هذا المدرّس قبل تغيير صلاحية الحساب.",
    ),
    "registered_students": ("Registered students in your scope", "الطلاب المسجلون ضمن صلاحياتك"),
    "registered_courses": ("Active courses in your scope", "المقررات النشطة ضمن صلاحياتك"),
    "empty_notice": (
        "University records are live. Attendance is not recorded in Phase 2.",
        "السجلات الجامعية متاحة. لا يُسجّل الحضور في المرحلة ٢.",
    ),
    "storage_detail": (
        "University records, password hashes, consent and audit history are stored locally. "
        "SQLite is not encrypted.",
        "تُخزن السجلات الجامعية وتجزئات كلمات المرور والموافقات والتدقيق محلياً. "
        "قاعدة SQLite غير مشفرة.",
    ),
    "about_detail": (
        "Version 0.2.0 · Native Qt Widgets · Phase 2\n"
        "License and distribution notices: docs/DEPENDENCIES_AND_MODELS.md.",
        "الإصدار 0.2.0 · واجهة Qt أصلية · المرحلة ٢\n"
        "إشعارات الترخيص والتوزيع: docs/DEPENDENCIES_AND_MODELS.md.",
    ),
    "future_detail": (
        "This module is planned for a later phase. It does not record attendance.",
        "هذه الوحدة مخططة لمرحلة لاحقة. لا تسجّل الحضور.",
    ),
    "course_history": ("Course history", "سجل المقررات"),
    "course_roster": ("View roster", "عرض قائمة الطلاب"),
    "privacy": ("Consent & privacy", "الموافقة والخصوصية"),
    "users": ("Instructors & accounts", "المدرّسون والحسابات"),
    "departments": ("Departments", "الأقسام"),
    "enrollments": ("Enrollments", "التسجيل في المقررات"),
    "audit": ("Audit log", "سجل التدقيق"),
    "phase_two": ("Phase 2 · University management", "المرحلة ٢ · إدارة الجامعة"),
    "login": ("Sign in", "تسجيل الدخول"),
    "setup_title": ("Create your administrator account", "إنشاء حساب المسؤول"),
    "login_title": ("Welcome to your workspace", "مرحباً بك في مساحة العمل"),
    "setup_help": (
        "First launch: choose your own administrator credentials. No default password exists.",
        "التشغيل الأول: اختر بيانات حساب المسؤول. لا توجد كلمة مرور افتراضية.",
    ),
    "login_help": (
        "Sign in with a local university account. Your data stays on this computer.",
        "سجّل الدخول بحساب جامعي محلي. تبقى البيانات على هذا الحاسوب.",
    ),
    "setup": ("Create administrator", "إنشاء المسؤول"),
    "username": ("Username", "اسم المستخدم"),
    "full_name": ("Full name", "الاسم الكامل"),
    "password": ("Password", "كلمة المرور"),
    "confirm_password": ("Confirm password", "تأكيد كلمة المرور"),
    "password_help": (
        "Use a passphrase of 12–128 characters. Usernames use 3–64 Latin letters, "
        "digits, dots, hyphens or underscores.",
        "استخدم عبارة مرور من ١٢ إلى ١٢٨ حرفاً. "
        "اسم المستخدم من ٣ إلى ٦٤ حرفاً لاتينياً أو رقماً أو نقطة أو شرطة.",
    ),
    "logout": ("Sign out", "تسجيل الخروج"),
    "change_password": ("Change password", "تغيير كلمة المرور"),
    "old_password": ("Current password", "كلمة المرور الحالية"),
    "new_password": ("New password", "كلمة المرور الجديدة"),
    "password_changed": (
        "Password changed. Sign in again.",
        "تم تغيير كلمة المرور. سجّل الدخول مجدداً.",
    ),
    "working": ("Please wait…", "يرجى الانتظار…"),
    "administrator": ("Administrator", "مسؤول"),
    "instructor": ("Instructor", "مدرّس"),
    "role": ("Role", "الصلاحية"),
    "active": ("Active", "نشط"),
    "inactive": ("Inactive", "غير نشط"),
    "graduated": ("Graduated", "متخرج"),
    "archived": ("Archived", "مؤرشف"),
    "add": ("Add record", "إضافة سجل"),
    "edit": ("Edit selected", "تعديل المحدد"),
    "details": ("View details", "عرض التفاصيل"),
    "delete": ("Delete / archive", "حذف / أرشفة"),
    "cancel": ("Cancel", "إلغاء"),
    "cancel_lecture": ("Cancel lecture", "إلغاء المحاضرة"),
    "remove_enrollment": ("Remove enrollment", "إلغاء التسجيل"),
    "save_record": ("Save record", "حفظ السجل"),
    "manage_hint": (
        "Manage local university records. Changes are audited.",
        "إدارة السجلات الجامعية المحلية مع تدقيق التغييرات.",
    ),
    "readonly_hint": (
        "Your assigned courses and their academic records. Access is checked for every operation.",
        "مقرراتك المخصصة وسجلاتها الأكاديمية. تُفحص الصلاحيات لكل عملية.",
    ),
    "record_search": ("Search records…", "البحث في السجلات…"),
    "all": ("All", "الكل"),
    "department": ("Department", "القسم"),
    "academic_year": ("Study year (1–8)", "السنة الدراسية (١–٨)"),
    "student_number": ("Student ID", "رقم الطالب"),
    "email": ("Email (optional)", "البريد الإلكتروني (اختياري)"),
    "code": ("Course code", "رمز المقرر"),
    "name": ("Name", "الاسم"),
    "description": ("Description", "الوصف"),
    "instructor_id": ("Assigned instructor", "المدرّس المعيّن"),
    "department_id": ("Department", "القسم"),
    "course_id": ("Course", "المقرر"),
    "student_id": ("Student", "الطالب"),
    "lecture_date": ("Lecture date", "تاريخ المحاضرة"),
    "start_time": ("Start time", "وقت البداية"),
    "end_time": ("End time", "وقت النهاية"),
    "classroom": ("Classroom", "القاعة"),
    "scheduled": ("Scheduled", "مجدولة"),
    "completed": ("Completed", "مكتملة"),
    "cancelled": ("Cancelled", "ملغاة"),
    "created_at": ("Created (UTC)", "الإنشاء (UTC)"),
    "updated_at": ("Updated (UTC)", "التحديث (UTC)"),
    "enrolled_at": ("First enrolled (UTC)", "أول تسجيل (UTC)"),
    "withdrawn_at": ("Withdrawn (UTC)", "السحب (UTC)"),
    "recorded_at": ("Recorded (UTC)", "التسجيل (UTC)"),
    "consent_at": ("Consent given (UTC)", "الموافقة (UTC)"),
    "recorded_by": ("Recorded by", "سجّله"),
    "purpose": ("Processing purpose", "غرض المعالجة"),
    "policy_version": ("Policy version", "إصدار السياسة"),
    "notes": ("Administrative notes (optional)", "ملاحظات إدارية (اختياري)"),
    "granted": ("Granted", "موافقة"),
    "refused": ("Refused", "رفض"),
    "withdrawn": ("Withdrawn", "مسحوبة"),
    "record_consent": ("Record consent decision", "تسجيل قرار الموافقة"),
    "withdraw_consent": ("Withdraw consent", "سحب الموافقة"),
    "explicit": (
        "The student explicitly agreed to this purpose and policy version.",
        "وافق الطالب صراحةً على هذا الغرض وإصدار السياسة.",
    ),
    "consent_explanation": (
        "Intended future use: local face matching for classroom attendance. Explain the purpose, "
        "retention, withdrawal and non-biometric alternative to the student before recording "
        "a decision. University authorization and applicable privacy law need separate review. "
        "This build cannot capture faces or store biometric templates.",
        "الاستخدام المستقبلي المقصود: مطابقة الوجه محلياً لحضور المحاضرات. "
        "اشرح الغرض والاحتفاظ والسحب والبديل غير الحيوي للطالب قبل تسجيل القرار. "
        "يلزم تقييم تفويض الجامعة وقانون الخصوصية المطبق بشكل مستقل. "
        "لا يلتقط هذا الإصدار الوجوه ولا يخزن بصمات حيوية.",
    ),
    "eligibility": ("Check consent eligibility", "فحص أهلية الموافقة"),
    "consent_valid": (
        "Current consent is valid for this policy. "
        "Biometric enrollment remains disabled in Phase 2.",
        "الموافقة الحالية صالحة لهذه السياسة. يبقى التسجيل الحيوي معطلاً في المرحلة ٢.",
    ),
    "consent_invalid": (
        "No valid current consent for this policy. Biometric enrollment is disabled.",
        "لا توجد موافقة حالية صالحة لهذه السياسة. التسجيل الحيوي معطل.",
    ),
    "timestamp": ("Timestamp (UTC)", "الوقت (UTC)"),
    "actor": ("Actor", "المنفذ"),
    "action": ("Action", "الإجراء"),
    "entity_type": ("Entity", "الكيان"),
    "entity_id": ("Entity ID", "رقم الكيان"),
    "id": ("ID", "الرقم"),
    "user_id": ("User ID", "رقم المستخدم"),
    "previous": ("Previous", "السابق"),
    "next": ("Next", "التالي"),
    "audit_hint": (
        "Append-only events · up to 500 per page · timestamps in UTC",
        "أحداث غير قابلة للتعديل · حتى ٥٠٠ في الصفحة · التوقيت UTC",
    ),
    "empty_records": ("No records match these filters.", "لا توجد سجلات تطابق هذه التصفية."),
    "record_saved": ("Record saved.", "تم حفظ السجل."),
    "confirm_title": ("Confirm change", "تأكيد التغيير"),
    "confirm_delete": (
        "Continue with this change? Students with academic or consent history are archived, "
        "not erased. Other referenced records cannot be deleted.",
        "هل تريد المتابعة؟ يُؤرشف الطلاب ذوو السجل الأكاديمي أو الموافقات ولا تُمحى بياناتهم. "
        "لا يمكن حذف السجلات المرتبطة الأخرى.",
    ),
    "confirmation_required": (
        "Confirm this action before continuing.",
        "أكد الإجراء قبل المتابعة.",
    ),
    "select_record": ("Select a record first.", "حدد سجلاً أولاً."),
    "permission_denied": (
        "Your account is not authorized for this operation.",
        "حسابك غير مخول بهذا الإجراء.",
    ),
    "session_expired": (
        "Your session expired or was revoked. Sign in again.",
        "انتهت الجلسة أو أُلغيت. سجّل الدخول مجدداً.",
    ),
    "invalid_credentials": (
        "Sign-in failed. Check your credentials and account status. "
        "After repeated failures, wait five minutes.",
        "فشل تسجيل الدخول. تحقق من البيانات وحالة الحساب. انتظر خمس دقائق بعد المحاولات المتكررة.",
    ),
    "password_length": (
        "Use a nonblank password of 12–128 characters.",
        "استخدم كلمة مرور غير فارغة من ١٢ إلى ١٢٨ حرفاً.",
    ),
    "password_mismatch": (
        "The password confirmation does not match.",
        "تأكيد كلمة المرور غير مطابق.",
    ),
    "username_format": (
        "Username must be 3–64 Latin letters/digits with optional . _ - characters.",
        "اسم المستخدم من ٣ إلى ٦٤ حرفاً لاتينياً أو رقماً مع السماح بـ . _ -",
    ),
    "invalid_input": (
        "Check required fields and maximum lengths.",
        "تحقق من الحقول المطلوبة والأطوال القصوى.",
    ),
    "invalid_year": ("Study year must be between 1 and 8.", "يجب أن تكون السنة الدراسية بين ١ و٨."),
    "invalid_email": (
        "Enter a valid email address or leave it blank.",
        "أدخل بريداً إلكترونياً صالحاً أو اتركه فارغاً.",
    ),
    "duplicate_or_dependency": (
        "A unique value already exists, or a related record prevents this change.",
        "توجد قيمة مكررة أو يمنع سجل مرتبط هذا التغيير.",
    ),
    "duplicate_enrollment": (
        "This student already has an active enrollment in this course.",
        "الطالب مسجل بالفعل في هذا المقرر.",
    ),
    "has_dependencies": (
        "This record has academic history or dependent records. Deactivate it instead.",
        "لهذا السجل تاريخ أكاديمي أو سجلات مرتبطة. عطّله بدلاً من الحذف.",
    ),
    "inactive_dependency": (
        "The student, course or department must be active for this operation.",
        "يجب أن يكون الطالب والمقرر والقسم نشطين لهذا الإجراء.",
    ),
    "not_found": (
        "This record is no longer available. Refresh the list.",
        "السجل لم يعد متاحاً. حدّث القائمة.",
    ),
    "last_administrator": (
        "The last active administrator cannot be deactivated or demoted.",
        "لا يمكن تعطيل آخر مسؤول نشط أو تقليل صلاحيته.",
    ),
    "invalid_instructor": (
        "Choose an active instructor assigned to this course.",
        "اختر مدرّساً نشطاً معيّناً لهذا المقرر.",
    ),
    "scheduled_assignment": (
        "Cancel scheduled lectures before changing this assignment or deactivating the course.",
        "ألغِ المحاضرات المجدولة قبل تغيير المدرّس أو تعطيل المقرر.",
    ),
    "invalid_times": (
        "End time must be after start time on the same day.",
        "يجب أن يكون وقت النهاية بعد البداية في اليوم نفسه.",
    ),
    "schedule_conflict": (
        "This time overlaps another lecture for the classroom, instructor or course.",
        "يتداخل الموعد مع محاضرة أخرى للقاعة أو المدرّس أو المقرر.",
    ),
    "completed_lecture": (
        "A completed lecture cannot be cancelled.",
        "لا يمكن إلغاء محاضرة مكتملة.",
    ),
    "archived_record": (
        "Archived student records are read only.",
        "سجلات الطلاب المؤرشفة للقراءة فقط.",
    ),
    "explicit_consent_required": (
        "Explicit agreement is required to record granted consent.",
        "يلزم اتفاق صريح لتسجيل الموافقة.",
    ),
    "no_active_consent": (
        "There is no active consent for this purpose to withdraw.",
        "لا توجد موافقة نشطة لهذا الغرض لسحبها.",
    ),
    "setup_completed": (
        "Administrator setup is already complete. Sign in instead.",
        "تم إعداد المسؤول مسبقاً. سجّل الدخول.",
    ),
    "use_change_password": (
        "Use the account's Change password action.",
        "استخدم إجراء تغيير كلمة مرور الحساب.",
    ),
    "storage_error": (
        "Could not access local storage. Check disk access and retry.",
        "تعذر الوصول للتخزين المحلي. تحقق من الصلاحيات وأعد المحاولة.",
    ),
    "close": ("Close", "إغلاق"),
}
