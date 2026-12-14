"""Small typed-by-key catalog. Keep all displayed prose out of service classes."""

STRINGS: dict[str, tuple[str, str]] = {
    "brand": ("Smart Attendance", "الحضور الذكي"),
    "brand_sub": ("AI · UNIVERSITY EDITION", "الذكاء الاصطناعي · الجامعات"),
    "workspace": ("WORKSPACE", "مساحة العمل"),
    "dashboard": ("Dashboard", "لوحة المعلومات"),
    "students": ("Students", "الطلاب"),
    "courses": ("Courses", "المقررات"),
    "lectures": ("Lectures", "المحاضرات"),
    "live": ("Live Attendance", "الحضور المباشر"),
    "records": ("Attendance Records", "سجلات الحضور"),
    "reports": ("Reports", "التقارير"),
    "settings": ("Settings", "الإعدادات"),
    "privacy": ("Privacy & Security", "الخصوصية والأمان"),
    "local_first": ("LOCAL WORKSPACE", "مساحة عمل محلية"),
    "local_detail": ("Your computer. Your data.", "حاسوبك. بياناتك."),
    "phase_one": ("Phase 1 · Foundation", "المرحلة ١ · الأساس"),
    "desktop": ("University workspace / Desktop", "مساحة الجامعة / سطح المكتب"),
    "database_ready": ("●  Local database ready", "●  قاعدة البيانات المحلية جاهزة"),
    "database_error": ("Database unavailable", "قاعدة البيانات غير متاحة"),
    "overview": ("Campus overview", "نظرة عامة على الجامعة"),
    "overview_sub": (
        "One workspace. A clearer view of every classroom.",
        "مساحة واحدة لرؤية أوضح لكل قاعة.",
    ),
    "refresh": ("Refresh", "تحديث"),
    "preview_badge": ("SYNTHETIC PREVIEW", "معاينة ببيانات اصطناعية"),
    "demo_notice": (
        "Sample data only. No camera is running and no attendance is being recorded.",
        "بيانات تجريبية فقط. لا توجد كاميرا قيد التشغيل ولا يُسجل الحضور.",
    ),
    "empty_notice": (
        "Your workspace is ready. Explore the dashboard with optional sample data.",
        "مساحة العمل جاهزة. استكشف اللوحة باستخدام بيانات تجريبية اختيارية.",
    ),
    "enable_preview": ("Preview sample data", "معاينة بيانات تجريبية"),
    "exit_preview": ("Exit preview", "إنهاء المعاينة"),
    "total_students": ("Total students", "إجمالي الطلاب"),
    "active_courses": ("Active courses", "المقررات النشطة"),
    "current_lecture": ("Current lecture", "المحاضرة الحالية"),
    "present_students": ("Present students", "الطلاب الحاضرون"),
    "pending_reviews": ("Pending reviews", "المراجعات المعلقة"),
    "attendance_rate": ("Attendance rate", "نسبة الحضور"),
    "sample_roster": ("Example campus roster", "قائمة جامعية تجريبية"),
    "sample_courses": ("Example course catalog", "مقررات تجريبية"),
    "sample_lecture": ("Example · Room B-204", "مثال · القاعة B-204"),
    "on_time": ("On-time, confirmed", "حضور مؤكد في الموعد"),
    "requires_review": ("Unresolved, not absent", "غير محسوم، وليس غياباً"),
    "confirmed_roster": ("Confirmed / lecture roster", "الحضور المؤكد / قائمة المحاضرة"),
    "not_selected": ("Not selected", "غير محددة"),
    "no_data": ("No records yet", "لا توجد سجلات بعد"),
    "attendance_overview": ("Attendance overview", "نظرة عامة على الحضور"),
    "example_week": ("Example week", "أسبوع تجريبي"),
    "confirmed": ("Confirmed attendance", "الحضور المؤكد"),
    "chart_empty": (
        "Statistics will appear when attendance is implemented.",
        "ستظهر الإحصاءات بعد تنفيذ تسجيل الحضور.",
    ),
    "weekdays": ("Mon,Tue,Wed,Thu,Fri", "الإثنين,الثلاثاء,الأربعاء,الخميس,الجمعة"),
    "camera_preview": ("Entrance camera", "كاميرا المدخل"),
    "not_connected": ("NOT IMPLEMENTED", "غير منفذ بعد"),
    "camera_title": ("Your entrance, in view", "رؤية مدخل القاعة"),
    "camera_detail": (
        "USB camera setup and live preview arrive in Phase 3.",
        "إعداد كاميرا USB والمعاينة المباشرة في المرحلة ٣.",
    ),
    "review_title": ("Instructor review", "مراجعة المدرّس"),
    "review_detail": (
        "Review and verification arrive in Phase 6. "
        "Uncertain matches never become automatic absences.",
        "المراجعة والتحقق في المرحلة ٦. النتائج غير المؤكدة لا تتحول إلى غياب تلقائي.",
    ),
    "recent_activity": ("Attendance activity", "نشاط الحضور"),
    "sample_rows": ("Four synthetic examples · read only", "أربعة أمثلة اصطناعية · للقراءة فقط"),
    "search": ("Search name or student ID…", "ابحث بالاسم أو رقم الطالب…"),
    "all_statuses": ("All statuses", "جميع الحالات"),
    "student": ("Student", "الطالب"),
    "student_id": ("Student ID", "رقم الطالب"),
    "course": ("Course", "المقرر"),
    "time": ("Time", "الوقت"),
    "status": ("Status", "الحالة"),
    "present": ("Present", "حاضر"),
    "late": ("Late", "متأخر"),
    "manual": ("Manually verified", "تم التحقق يدوياً"),
    "no_matches": (
        "No matching sample records. Try another search or filter.",
        "لا توجد أمثلة مطابقة. جرّب بحثاً أو تصفية أخرى.",
    ),
    "activity_empty": (
        "No attendance records yet. Recording will be added in Phase 6.",
        "لا توجد سجلات حضور بعد. سيضاف التسجيل في المرحلة ٦.",
    ),
    "settings_sub": ("Make this workspace feel at home.", "اضبط مساحة العمل بما يناسبك."),
    "interface": ("Interface preferences", "تفضيلات الواجهة"),
    "language": ("Display language", "لغة العرض"),
    "language_help": (
        "Language and reading direction update when you save.",
        "تُحدّث اللغة واتجاه القراءة عند الحفظ.",
    ),
    "demo_toggle": ("Show synthetic dashboard preview", "عرض معاينة ببيانات اصطناعية"),
    "demo_help": (
        "Preview data stays in memory. It is never saved as student or attendance records.",
        "تبقى بيانات المعاينة في الذاكرة ولا تُحفظ كسجلات طلاب أو حضور.",
    ),
    "save": ("Save preferences", "حفظ التفضيلات"),
    "revert": ("Revert changes", "تراجع عن التغييرات"),
    "saved": ("Preferences saved on this computer.", "حُفظت التفضيلات على هذا الحاسوب."),
    "save_error": (
        "Could not save preferences. Check disk space and access, then try again.",
        "تعذر حفظ التفضيلات. تحقق من مساحة القرص والصلاحيات ثم أعد المحاولة.",
    ),
    "refresh_error": (
        "Could not refresh the workspace. Check local database access and try again.",
        "تعذر تحديث مساحة العمل. تحقق من الوصول إلى قاعدة البيانات المحلية وأعد المحاولة.",
    ),
    "refreshed": ("Workspace refreshed.", "تم تحديث مساحة العمل."),
    "local_storage": ("Local storage", "التخزين المحلي"),
    "storage_detail": (
        "Only interface preferences are stored in Phase 1. SQLite is not encrypted.",
        "تُخزن تفضيلات الواجهة فقط في المرحلة ١. قاعدة SQLite غير مشفرة.",
    ),
    "database_path": ("Database", "قاعدة البيانات"),
    "logs_path": ("Operational logs", "سجلات التشغيل"),
    "exports_path": ("Future exports", "التصدير المستقبلي"),
    "about": ("About this build", "حول هذا الإصدار"),
    "about_detail": (
        "Version 0.1.0 · Native Qt Widgets\nBuilt with PySide6 / Qt. LGPL notices and "
        "distribution obligations are documented in docs/DEPENDENCIES_AND_MODELS.md.",
        "الإصدار 0.1.0 · واجهة Qt أصلية\nبُني باستخدام PySide6 / Qt. "
        "توثيق تراخيص LGPL والتوزيع في docs/DEPENDENCIES_AND_MODELS.md.",
    ),
    "planned": ("Planned for Phase {phase}", "مخطط للمرحلة {phase}"),
    "future_detail": (
        "This module is not implemented in the Phase 1 foundation. "
        "No records can be created or changed here.",
        "هذه الوحدة غير منفذة في المرحلة ١. لا يمكن إنشاء سجلات أو تعديلها هنا.",
    ),
    "back_dashboard": ("Back to dashboard", "العودة إلى لوحة المعلومات"),
    "privacy_detail": (
        "Phase 1 stores display preferences only. Authentication, role permissions, consent, "
        "biometric encryption, deletion and secure backups are future work. "
        "No camera, images or embeddings are used in this build.",
        "تخزن المرحلة ١ تفضيلات العرض فقط. المصادقة والصلاحيات والموافقة وتشفير البيانات "
        "الحيوية وحذفها والنسخ الآمن أعمال مستقبلية. "
        "لا تُستخدم الكاميرا أو الصور أو البصمات الوجهية في هذا الإصدار.",
    ),
}


from app.ui.phase2_strings import STRINGS as PHASE_TWO_STRINGS  # noqa: E402

STRINGS.update(PHASE_TWO_STRINGS)

from app.ui.phase3_strings import STRINGS as PHASE_THREE_STRINGS  # noqa: E402

STRINGS.update(PHASE_THREE_STRINGS)

from app.ui.phase4_strings import STRINGS as PHASE_FOUR_STRINGS  # noqa: E402

STRINGS.update(PHASE_FOUR_STRINGS)

from app.ui.phase5_strings import STRINGS as PHASE_FIVE_STRINGS  # noqa: E402

STRINGS.update(PHASE_FIVE_STRINGS)

from app.ui.phase6_strings import STRINGS as PHASE_SIX_STRINGS  # noqa: E402

STRINGS.update(PHASE_SIX_STRINGS)


def tr(key: str, language: str = "en", **values: object) -> str:
    return STRINGS[key][1 if language == "ar" else 0].format(**values)
