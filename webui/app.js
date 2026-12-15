(() => {
  'use strict';

  // ═════ [01-HEADER] ═════════════════════════════════════════════
  // بداية IIFE + storage + state + $ + api + text + initials
  // ══════════════════════════════════════════════════════════════
  const storage = (() => { try { const store = window.localStorage; return { get:(k,f)=>{try{return store.getItem(k)||f}catch(_){return f}}, set:(k,v)=>{try{store.setItem(k,v)}catch(_){}} }; } catch(_) { return { get:(_k,f)=>f, set:()=>{} }; } })();
  const state = { games: [], queue: [], query: '', page: 0, pageSize: 84, theme: storage.get('sb3-theme','red'), user: {}, avatar: '', userCount: null, badgeLoginActive: false, hasSavedSession: false };
  const $ = id => document.getElementById(id);
  const api = () => window.pywebview && window.pywebview.api ? window.pywebview.api : null;
  const text = (v, f='') => String(v ?? f);
  const initials = n => text(n,'SB').trim().split(/\s+/).map(x=>x[0]).join('').slice(0,2).toUpperCase() || 'SB';

  // ═════ [02-TRANSLATIONS] ═══════════════════════════════════════
  // كائن الترجمة الكامل (إنجليزي + عربي)
  // ══════════════════════════════════════════════════════════════
  const TRANSLATIONS = {
    en: { login_desc:'Sign in with your Discord account to continue.', membership_desc:"Join the server to use the app. Verification may take a little longer due to Discord's algorithms.", settings_note:'Customize the app color and check for updates.', updates:'Updates', check_updates:'Check for updates', app_color:'App color', language:'Language', support_desc:'Join the official Discord server for help, updates and community support.', badges_login_hint:'Sign in with Discord to use this feature.', clear_cache:'App data', clear_cache_note:'This deletes all saved data, including login and settings, then restarts the app.', clear_cache_button:'Clear all app data and restart', refresh_progress:'Refresh', refresh_progress_title:'Refresh badge progress' },
    ar: {
      login_desc:'سجّل الدخول بحساب Discord للمتابعة إلى الأداة.', membership_desc:'انضم إلى الخادم لتتمكن من استخدام الأداة. قد يتأخر التحقق قليلًا بسبب خوارزميات Discord.',
      'Sign in with your Discord account to continue.':'سجّل الدخول بحساب Discord للمتابعة إلى الأداة.',
      settings_note:'خصّص لون الأداة وتحقق من وجود تحديثات.', updates:'التحديثات', check_updates:'التحقق من التحديثات', app_color:'لون الأداة', language:'اللغة',
      clear_cache:'بيانات الأداة', clear_cache_note:'سيُحذف كل شيء محفوظ، بما فيه تسجيل الدخول والإعدادات، ثم ستُعاد تشغيل الأداة.', clear_cache_button:'مسح كل بيانات الأداة وإعادة التشغيل', refresh_progress:'تحديث', refresh_progress_title:'تحديث تقدم الشارات',
      'App data':'بيانات الأداة', 'This deletes all saved app data, including your Discord login and settings.':'سيُحذف كل ما حُفظ للأداة، بما فيه تسجيل دخول Discord والإعدادات.', 'Clear all app data and restart':'مسح كل بيانات الأداة وإعادة التشغيل', 'Refresh':'تحديث', 'Refresh badge progress':'تحديث تقدم الشارات',
      'Refreshing…':'جارٍ تحديث التقدم…', 'Clearing app data and restarting…':'جارٍ مسح البيانات وإعادة التشغيل…', 'Restarting…':'جارٍ إعادة التشغيل…', 'Completed:':'المكتمل:', 'games':'ألعاب', 'hours':'ساعة', 'Remaining to submit:':'المتبقي للإرسال:', 'to submit':'للإرسال',
      'This will permanently delete the entire saved app-data folder, including your Discord login, settings, badge history and saved game paths, then restart the app. You will need to sign in again. Any running quests will also stop. Continue?':'سيحذف هذا نهائيًا مجلد بيانات الأداة بالكامل، بما فيه تسجيل دخول Discord والإعدادات وسجل الشارات ومسارات الألعاب المحفوظة، ثم يعيد تشغيل الأداة. ستحتاج إلى تسجيل الدخول مجددًا، وستتوقف المهام قيد التشغيل. هل تريد المتابعة؟',
      'The badge task is still stopping. Try again in a moment.':'لا تزال مهمة الشارات قيد الإيقاف. حاول مجددًا بعد لحظة.', 'Could not clear app data or restart.':'تعذر مسح بيانات الأداة أو إعادة تشغيلها.',
      support_desc:'انضم إلى خادم Discord الرسمي للحصول على المساعدة والتحديثات والدعم.',
      "Join the server to use the app. Verification may take a little longer due to Discord's algorithms.":'انضم إلى الخادم لتتمكن من استخدام الأداة. قد يتأخر التحقق قليلًا بسبب خوارزميات Discord.',
      'Back to sign in':'العودة إلى تسجيل الدخول',
      'Customize the app color and check for updates.':'خصّص لون التطبيق وتحقق من وجود تحديثات.', 'Updates':'التحديثات',
      'Check for updates':'التحقق من التحديثات', 'App color':'لون التطبيق', 'Language':'اللغة',
      'Join the official Discord server for help, updates and community support.':'انضم إلى خادم Discord الرسمي للحصول على المساعدة والتحديثات والدعم.',
      'Unique signed-in accounts':'عدد الحسابات الفريدة التي سجلت الدخول', 'Window controls':'أزرار النافذة',
      'Welcome To SB3 Tool':'مرحبًا بك في أداة SB3', 'Sign in with Discord':'تسجيل الدخول باستخدام Discord',
      'Join the SB3 server':'انضم إلى خادم SB3', 'Join the server':'الانضمام إلى الخادم',
      'Sign out':'تسجيل الخروج', 'A new update is available':'يتوفر تحديث جديد', 'Current version:':'الإصدار الحالي:', 'New version:':'الإصدار الجديد:',
      'The update is required to continue.':'يلزم تثبيت التحديث للمتابعة.', 'Time remaining: calculating…':'الوقت المتبقي: جارٍ الحساب…',
      'Update size: calculating…':'حجم التحديث: جارٍ الحساب…', 'Install update':'تثبيت التحديث', 'Cancel':'إلغاء', 'Badges':'الشارات',
      'Featured Discord games':'ألعاب Discord المميزة', 'Preparing your library':'جارٍ تجهيز مكتبتك', 'Ready':'جاهز', 'Load more':'تحميل المزيد',
      'Quest queue':'قائمة المهام', 'selected':'محدد', 'Stop all':'إيقاف الكل', 'Support':'الدعم', 'Settings':'الإعدادات',
      'Classic black':'أسود كلاسيكي', 'Midnight blue':'أزرق ليلي', 'Graphite':'رمادي فحمي', 'Calm silver':'فضي هادئ',
      'Black and red':'أسود وأحمر', 'Soft purple':'بنفسجي هادئ', 'Calm turquoise':'فيروزي هادئ', 'White':'أبيض', 'English':'الإنجليزية',
      'SB3 Support Server':'خادم دعم SB3', 'Join Discord server':'الانضمام إلى خادم Discord', 'User':'المستخدم',
      'Badges take approx. 1–3 days to update on your profile.':'قد تستغرق الشارات من يوم إلى 3 أيام لتظهر في ملفك الشخصي.',
      'Game Badges':'شارات الألعاب', 'Member':'الأعضاء', 'Users':'المستخدمون', 'Streaming Hours':'ساعات البث', 'In Development':'قيد التطوير', 'Newcomer':'وافد جديد', 'Fledgling':'ناشئ', 'Breakout':'منطلق', 'Standout':'بارز', 'Trendsetter':'رائد', 'Headliner':'نجم رئيسي', 'Star':'نجم', 'Sensation':'ظاهرة', 'Visionary':'صاحب رؤية', 'Phenomenon':'ظاهرة استثنائية', '1 hour':'ساعة واحدة', '5 hours':'5 ساعات', '20 hours':'20 ساعة', '75 hours':'75 ساعة', '150 hours':'150 ساعة', '300 hours':'300 ساعة', '500 hours':'500 ساعة', '1,000 hours':'1,000 ساعة', '2,000 hours':'2,000 ساعة', '5,000+ hours':'5,000+ ساعة', 'locked':'مقفلة', 'Estimated remaining time:':'الوقت المتبقي التقديري:', 'Add one hour':'إضافة ساعة واحدة', 'Sign in to Discord Web':'تسجيل الدخول إلى Discord Web', 'Sign in with Discord to use this feature.':'سجّل الدخول إلى Discord لاستخدام هذه الميزة.', 'Continue with Discord':'المتابعة باستخدام Discord',
      'Before selecting badges, you need to sign in to Discord Web. A separate window will open for login.':'سجّل الدخول إلى Discord Web قبل اختيار الشارات. ستُفتح نافذة منفصلة لتسجيل الدخول.',
      'Login to Discord Web':'تسجيل الدخول إلى Discord Web', 'After login completes, the badge selection will appear here.':'بعد اكتمال تسجيل الدخول، ستظهر خيارات الشارات هنا.',
      'Selection summary':'ملخص الاختيار', 'Game Variety':'تنوع الألعاب',
      'Custom':'مخصص', 'Games':'عدد الألعاب', 'Hours':'الساعات', 'Games (1–100)':'الألعاب (1–100)', 'Hours (1–5000)':'الساعات (1–5000)', 'Completed':'مكتملة', 'Badge scan is still running. Try again.':'لا يزال فحص الشارات جاريًا. حاول مرة أخرى.', 'Estimated duration:':'المدة التقديرية:', 'Enter a valid positive whole number.':'أدخل عددًا صحيحًا موجبًا.', 'Previous':'السابق', 'Next':'التالي', 'Game Time':'وقت اللعب', 'hrs':'ساعات', 'None':'لا يوجد',
      'Adventurer':'مغامر', 'Voyager':'رحّالة', 'Maverick':'مستكشف', 'Polymath':'متعدد المواهب', 'Universalist':'شامل', 'Master':'خبير',
      'Expert':'محترف', 'Veteran':'مخضرم', 'Elite':'نخبة', 'Legend':'أسطورة', 'Mythic':'خرافي', 'Initiate':'مبتدئ', 'Novice':'ناشئ',
      'Regular':'منتظم', 'Adept':'ماهر', 'Proficient':'متقن', 'Devoted':'مخلص', 'Seasoned':'متمرس', 'Ironclad':'صلب',
      'Unshakeable':'راسخ', 'Eternal':'أبدي', 'HypeSquad':'فريق الحماس', 'Bravery':'الشجاعة', 'Brilliance':'التألق', 'Balance':'التوازن',
      'Variety':'التنوع', 'Time':'الوقت', 'Estimated remaining:':'الوقت المتبقي التقديري:', 'Section':'القسم', 'Batch':'الدفعة', 'Waiting':'بانتظار البدء', 'badge':'شارة',
      'Overall progress':'التقدم الإجمالي', 'Select at least one badge to start.':'اختر شارة واحدة على الأقل للبدء.',
      'Total estimated time:':'إجمالي الوقت التقديري:', 'Calculating…':'جارٍ الحساب…', 'Unavailable':'غير متاح',
      'Estimated time remaining':'الوقت المتبقي التقديري', 'Successfully submitted:':'أُرسل بنجاح:', 'Remaining:':'المتبقي:',
      'Confirm selected requests':'تأكيد الطلبات المحددة', 'Review these choices before starting. No request is sent until you confirm.':'راجع هذه الاختيارات قبل البدء. لن يُرسل أي طلب حتى تؤكد.',
      'Back to edit':'العودة للتعديل', 'Confirm and start':'تأكيد وبدء',
      'Counts show requests accepted by Discord; badge totals may update later.':'تعرض الأعداد الطلبات التي قبلتها Discord؛ وقد يتأخر تحديث إجمالي الشارات.',
      'All selected requests were accepted by Discord. Badge totals may update later.':'قبلت Discord جميع الطلبات المحددة. قد يتأخر تحديث إجمالي الشارات.',
      'Some requests were not submitted. Review the completed and remaining counts below.':'لم تُرسل بعض الطلبات. راجع عدد ما أُرسل والمتبقي أدناه.',
      'Request cancelled. Successfully submitted counts remain visible.':'أُلغي الطلب. ستبقى أعداد ما أُرسل بنجاح ظاهرة.',
      'Request stopped because of an error. Successfully submitted counts remain visible.':'توقف الطلب بسبب خطأ. ستبقى أعداد ما أُرسل بنجاح ظاهرة.',
      'Waiting for Discord responses…':'بانتظار استجابات Discord…', 'Current section:':'القسم الحالي:',
      'Start Selected Badges':'بدء الشارات المحددة', 'Are you sure?':'هل أنت متأكد؟',
      'Do you want to sign out of SB3 Quest Completer?':'هل تريد تسجيل الخروج من SB3 Quest Completer؟', 'Yes':'نعم', 'No':'لا',
      'Search games or Discord task ID':'ابحث عن لعبة أو معرّف مهمة Discord', 'Search':'بحث', 'Close':'إغلاق', 'Account':'الحساب',
      'No games match your search.':'لا توجد ألعاب تطابق بحثك.', 'Your queue is empty.':'قائمة المهام فارغة.', 'Already in queue':'موجودة في القائمة بالفعل',
      'Add':'إضافة', 'Run':'تشغيل', 'Stop':'إيقاف', 'Remove':'إزالة', 'Running':'قيد التشغيل', 'Showing':'عرض', 'of':'من',
      'Added:':'أُضيفت:', 'Checking for updates…':'جارٍ التحقق من التحديثات…', 'A new update is available.':'يتوفر تحديث جديد.',
      'You are up to date.':'لديك أحدث إصدار.', 'Could not check for updates.':'تعذر التحقق من التحديثات.',
      'Ready:':'جاهز:', 'section(s) selected.':'قسم محدد.',
      'Bridge not ready.':'الجسر غير جاهز.',
      'Opening Discord login…':'جارٍ فتح تسجيل الدخول إلى Discord…', 'Login failed:':'فشل تسجيل الدخول:', 'Login error:':'خطأ في تسجيل الدخول:',
      'Logged in to Discord Web':'تم تسجيل الدخول إلى Discord Web',
      'Discord sign-in could not be confirmed. Close the Discord window and try again.':'تعذر تأكيد تسجيل الدخول إلى Discord. أغلق نافذته ثم حاول مجددًا.',
      'Discord sign-in timed out. Finish signing in in the Discord window and try again.':'انتهت مهلة تسجيل الدخول إلى Discord. أكمل تسجيل الدخول في نافذته ثم حاول مجددًا.',
      'Discord login helper returned no result. Update the app and try again.':'لم تُرجع أداة تسجيل الدخول نتيجة. حدّث التطبيق ثم حاول مجددًا.',
      'Discord login helper stopped unexpectedly. Update the app and try again (':'توقفت أداة تسجيل الدخول بشكل غير متوقع. حدّث التطبيق ثم حاول مجددًا (',
      'Please login to Discord Web first.':'سجّل الدخول إلى Discord Web أولًا.',
      'Please select at least one badge':'اختر شارة واحدة على الأقل', 'Badge system running…':'نظام الشارات قيد التشغيل…',
      'Badge system started':'بدأ نظام الشارات', 'Session expired. Please login again.':'انتهت صلاحية الجلسة. سجّل الدخول مجددًا.',
      'Error:':'خطأ:', 'Badge system cancelled':'تم إلغاء نظام الشارات', 'Cancelled.':'تم الإلغاء.',
      'Badge system completed. Check your Discord in 1-3 days.':'اكتمل نظام الشارات. تحقق من Discord خلال يوم إلى 3 أيام.',
      'Badge system completed':'اكتمل نظام الشارات', 'Opening support server':'جارٍ فتح خادم الدعم',
      'Checking your server membership…':'جارٍ التحقق من عضويتك في الخادم…', 'Could not check membership.':'تعذر التحقق من العضوية.',
      'Membership check failed':'فشل التحقق من العضوية', 'Starting update download':'جارٍ بدء تنزيل التحديث', 'Cancelling update':'جارٍ إلغاء التحديث',
      'Starting sign-in…':'جارٍ بدء تسجيل الدخول…', 'Checking your Discord account…':'جارٍ التحقق من حساب Discord…', 'Could not initialize the app bridge. Check your connection and retry.':'تعذر تهيئة اتصال التطبيق. تحقق من اتصالك ثم حاول مجددًا.',
      'Web interface is running in safe preview mode':'تعمل الواجهة في وضع المعاينة الآمن', 'The sign-in check timed out. Your session was kept. Please retry.':'انتهت مهلة التحقق من تسجيل الدخول. احتفظنا بجلستك؛ حاول مجددًا.',
      'Sign-in check timed out. Your session was kept.':'انتهت مهلة التحقق من تسجيل الدخول. احتفظنا بجلستك.', 'Discord user':'مستخدم Discord',
      'Verified PC launcher':'مشغّل حاسوب موثّق', 'Game':'لعبة', 'game(s)':'لعبة', 'Showing {shown} of {total}':'عرض {shown} من {total}',
      '0 games':'0 ألعاب', '0 hrs':'0 ساعات', '1 hr':'ساعة واحدة', 'minimize':'تصغير', 'Maximize':'تكبير',
      'Opening Discord login':'جارٍ فتح تسجيل الدخول إلى Discord', 'Scan failed:':'فشل الفحص:',
      'Signed in successfully':'تم تسجيل الدخول بنجاح', 'You can close this page and return to the app.':'يمكنك إغلاق هذه الصفحة والعودة إلى التطبيق.',
      'Update required':'يلزم التحديث',
      'Minimize':'تصغير', 'Show password':'إظهار كلمة المرور', 'Hide password':'إخفاء كلمة المرور',
      'Join the server first, then try again.':'انضم إلى الخادم أولًا ثم حاول مجددًا.',
      'Membership confirmed.':'تم تأكيد العضوية.', 'Could not check membership. Please try again.':'تعذر التحقق من العضوية. حاول مجددًا.',
      'Discord login could not be completed':'تعذر إكمال تسجيل الدخول إلى Discord', 'You are not a member of the required server yet':'لست عضوًا في الخادم المطلوب بعد.',
      'Badge Error:':'خطأ في نظام الشارات:', '0s':'0 ث',
      'Requests is not installed':'لم يتم تثبيت Requests', 'Discord library ready':'تم تحميل مكتبة Discord',
      'Library unavailable:':'تعذر تحميل المكتبة:', 'Membership check failed:':'فشل التحقق من العضوية:',
      'Update information is not ready yet':'معلومات التحديث غير جاهزة بعد', 'Unknown size':'حجم غير معروف',
      'Time remaining:':'الوقت المتبقي:', 'Update size:':'حجم التحديث:',
      'Downloading update…':'جارٍ تنزيل التحديث…', 'Installing update…':'جارٍ تثبيت التحديث…',
      'Update failed:':'فشل التحديث:', 'Update cancelled':'تم إلغاء التحديث', 'Cancelling update…':'جارٍ إلغاء التحديث…',
      'No verified PC launcher found':'لم يتم العثور على مشغّل ألعاب موثوق على الحاسوب', 'Launch failed:':'فشل التشغيل:',
      'Clear all app data?':'هل تريد مسح كل بيانات الأداة؟',
      'This permanently deletes your saved app data, including your Discord login, settings, badge history and saved game paths. The app will restart, and any running quests will stop. You will need to sign in again.':'سيؤدي ذلك إلى حذف جميع بيانات الأداة المحفوظة نهائيًا، بما فيها تسجيل دخول Discord والإعدادات وسجل الشارات ومسارات الألعاب المحفوظة. ستُعاد تشغيل الأداة وستتوقف المهام الجارية، وستحتاج إلى تسجيل الدخول مجددًا.',
      'Delete data and restart':'مسح البيانات وإعادة التشغيل',
      'Badge requests submitted successfully':'تم إرسال طلبات الشارات بنجاح',
      'Badge Submission Failed':'فشل إرسال الشارات',
      'Partially Completed':'اكتمل جزئياً',
      'Technical details':'التفاصيل التقنية',
      'Copy':'نسخ', 'OK':'حسناً'
    }
  };

  // ═════ [03-LOCALIZATION] ═══════════════════════════════════════
  // translated(), AR_TO_EN, localizeDOM, observeLocalization, applyLanguage
  // ══════════════════════════════════════════════════════════════
  let activeLocale = storage.get('sb3-lang', 'en');
  const AR_TO_EN = Object.fromEntries(Object.entries(TRANSLATIONS.ar).filter(([k,v]) => k !== v && !/^[a-z_]+$/.test(k)).map(([k,v]) => [v,k]));
  function translated(value) {
    const raw = String(value ?? '');
    if (!raw.trim()) return raw;
    const leading = (raw.match(/^\s*/) || [''])[0], trailing = (raw.match(/\s*$/) || [''])[0];
    const core = raw.slice(leading.length, raw.length - trailing.length || undefined);
    let english = AR_TO_EN[core] || core;
    if (activeLocale !== 'ar' && english === core) {
      const downloading = core.match(/^جارٍ تنزيل التحديث…(?:\s+(\d+)%)?$/);
      if (downloading) english = `Downloading update…${downloading[1] ? ` ${downloading[1]}%` : ''}`;
    }
    if (english === core) {
      for (const [source, arabic] of Object.entries(TRANSLATIONS.ar).filter(([key]) => key.endsWith(':')).sort((a,b) => b[1].length - a[1].length)) {
        if (core.startsWith(arabic)) { english = source + core.slice(arabic.length); break; }
      }
    }
    if (english === core && activeLocale !== 'ar') {
      let match = core.match(/^([\d,]+) ألعاب$/);
      if (match) english = `${match[1]} games`;
      match = core.match(/^([\d,]+) ساعات$/);
      if (match) english = `${match[1]} hrs`;
      match = core.match(/^([\d,]+) ساعة واحدة$/);
      if (match) english = `${match[1]} hr`;
      match = core.match(/^([\d,]+) مهام محددة$/);
      if (match) english = `${match[1]} selected`;
      match = core.match(/^عرض ([\d,]+) من ([\d,]+)$/);
      if (match) english = `Showing ${match[1]} of ${match[2]}`;
      match = core.match(/^([\d,]+) ث$/);
      if (match) english = `${match[1]}s`;
      match = core.match(/^قيد التشغيل · (.+)$/);
      if (match) english = `Running · ${match[1]}`;
      match = core.match(/^جاهز: تم تحديد (\d+) من الأقسام\.$/);
      if (match) english = `Ready: ${match[1]} section(s) selected.`;
    }
    let localized = activeLocale === 'ar' ? (TRANSLATIONS.ar[english] || english) : english;
    if (activeLocale === 'ar') {
      for (const [source, arabic] of Object.entries(TRANSLATIONS.ar).filter(([key]) => key.endsWith(':')).sort((a,b) => b[0].length - a[0].length)) {
        if (english.startsWith(source)) { localized = arabic + english.slice(source.length); break; }
      }
    }
    if (activeLocale === 'ar') {
      let match = english.match(/^(\d[\d,]*) games$/);
      if (match) localized = `${match[1]} ألعاب`;
      match = english.match(/^Downloading update…(?:\s+(\d+)%)?$/);
      if (match) localized = `جارٍ تنزيل التحديث…${match[1] ? ` ${match[1]}%` : ''}`;
      match = english.match(/^(\d[\d,]*) hrs$/);
      if (match) localized = `${match[1]} ساعات`;
      match = english.match(/^(\d[\d,]*) selected$/);
      if (match) localized = `${match[1]} مهام محددة`;
      match = english.match(/^Showing ([\d,]+) of ([\d,]+)$/);
      if (match) localized = `عرض ${match[1]} من ${match[2]}`;
      match = english.match(/^(\d+)s$/);
      if (match) localized = `${match[1]} ث`;
      match = english.match(/^Running · (.+)$/);
      if (match) localized = `قيد التشغيل · ${match[1]}`;
      match = english.match(/^Ready: (\d+) section\(s\) selected\.$/);
      if (match) localized = `جاهز: تم تحديد ${match[1]} من الأقسام.`;
      match = english.match(/^Added: (.+)$/);
      if (match) localized = `أُضيفت: ${match[1]}`;
      if (english.startsWith('Login failed:')) localized = `فشل تسجيل الدخول:${english.slice('Login failed:'.length)}`;
      else if (english.startsWith('Login error:')) localized = `خطأ في تسجيل الدخول:${english.slice('Login error:'.length)}`;
      else if (english.startsWith('Badge Error:')) localized = `خطأ في نظام الشارات:${english.slice('Badge Error:'.length)}`;
      else if (english.startsWith('Error:')) localized = `خطأ:${english.slice('Error:'.length)}`;
      else if (english.startsWith('Scan failed:')) localized = `فشل الفحص:${english.slice('Scan failed:'.length)}`;
      else if (english.startsWith('Discord login helper stopped unexpectedly. Update the app and try again (')) localized = `توقفت أداة تسجيل الدخول بشكل غير متوقع. حدّث التطبيق ثم حاول مجددًا (${english.slice('Discord login helper stopped unexpectedly. Update the app and try again ('.length)}`;
    }
    return leading + localized + trailing;
  }
  const LOCALIZATION_SKIP = '.game-card h3,.queue-info strong,#menu-name,#badges-user-name,#badges-user-handle,.badge-name';
  function localizeTextNode(node) {
    const parent = node?.parentElement;
    if (!parent || parent.closest(LOCALIZATION_SKIP)) return;
    const current = node.nodeValue || '';
    const next = translated(current);
    if (next !== current) node.nodeValue = next;
  }
  function localizeAttribute(element, name) {
    if (!element?.hasAttribute?.(name)) return;
    const current = element.getAttribute(name);
    const next = translated(current);
    if (next !== current) element.setAttribute(name, next);
  }
  function localizeElementAttributes(element) {
    ['placeholder', 'title', 'aria-label'].forEach(name => localizeAttribute(element, name));
  }
  function localizeDOM(root = document.body) {
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) localizeTextNode(node);
    if (root.nodeType === 1) localizeElementAttributes(root);
    root.querySelectorAll?.('[placeholder],[title],[aria-label]').forEach(localizeElementAttributes);
  }
  function observeLocalization() {
    const observer = new MutationObserver(records => {
      records.forEach(record => {
        if (record.type === 'characterData') localizeTextNode(record.target);
        else if (record.type === 'attributes') localizeAttribute(record.target, record.attributeName);
        else record.addedNodes.forEach(node => {
          if (node.nodeType === Node.TEXT_NODE) localizeTextNode(node);
          else if (node.nodeType === Node.ELEMENT_NODE) localizeDOM(node);
        });
      });
    });
    observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['placeholder', 'title', 'aria-label'] });
  }
  function applyLanguage(lang = activeLocale) {
    activeLocale = TRANSLATIONS[lang] ? lang : 'en';
    const locale = activeLocale;
    document.documentElement.lang = locale;
    document.documentElement.dir = locale === 'ar' ? 'rtl' : 'ltr';
    document.body.dir = locale === 'ar' ? 'rtl' : 'ltr';
    document.body.lang = locale;
    document.documentElement.dataset.lang = locale;
    storage.set('sb3-lang', locale);
    localizeDOM(document.body);
    document.querySelectorAll('.language-choice').forEach(b => b.classList.toggle('active', b.dataset.lang === locale));
    renderGames();
    renderQueue();
    updateBadgeMeta('variety'); updateBadgeMeta('time'); updateBadgeMeta('hypesquad');
    updateBadgesStatus();
    localizeDOM(document.body);
  }

  // ═════ [04-THEME] ══════════════════════════════════════════════
  // THEMES + hexRgb + applyTheme
  // ══════════════════════════════════════════════════════════════
  const THEMES = { white:{accent:'#eeeeee',accent2:'#ffffff',danger:'#5b5b5b',line:'#4a4a4a',card:'#292929',cardHover:'#303030',panel:'#202020',input:'#151515',bg:'#0f0f0f',text:'#f2f2f2',dim:'#d4d4d4',muted:'#969696',success:'#9ac7a2'}, black:{accent:'#8b8f99',accent2:'#c3c7ce',danger:'#3c3f47',line:'#30333a',card:'#202124',cardHover:'#24272d',panel:'#15171b',input:'#0f1013',bg:'#090a0c',text:'#eceef2',dim:'#c5c9d1',muted:'#8f96a3',success:'#9abfa4'}, midnight:{accent:'#238fca',accent2:'#58b8e8',danger:'#263e5a',line:'#233e52',card:'#122b3b',cardHover:'#183750',panel:'#0d1d29',input:'#081720',bg:'#071018',text:'#e9f6ff',dim:'#b9d7e9',muted:'#7ea5b8',success:'#8ac4a0'}, graphite:{accent:'#477fbe',accent2:'#78a7df',danger:'#3a4659',line:'#34485e',card:'#17283a',cardHover:'#0b1118',panel:'#121c28',input:'#0d151f',bg:'#0b1118',text:'#e9f1fb',dim:'#bfd1e7',muted:'#8198b2',success:'#91b99e'}, silver:{accent:'#31a9c1',accent2:'#67d2e2',danger:'#31505a',line:'#2e5962',card:'#173339',cardHover:'#1d424b',panel:'#102326',input:'#0b191b',bg:'#081214',text:'#e9fbfd',dim:'#c1e1e5',muted:'#7ea8ad',success:'#8fc4a0'}, red:{accent:'#8f1d2d',accent2:'#b52a3c',danger:'#3a1017',line:'#4a2530',card:'#151011',cardHover:'#211316',panel:'#0d0b0c',input:'#090808',bg:'#100609',text:'#f4eeee',dim:'#c8b9ba',muted:'#8c797b',success:'#82a98c'}, purple:{accent:'#8f5ac2',accent2:'#bd8ae8',danger:'#442b5e',line:'#49365f',card:'#2a1b3b',cardHover:'#362447',panel:'#1b1026',input:'#120a19',bg:'#0e0915',text:'#f4edff',dim:'#d0bee5',muted:'#9d87b4',success:'#9cc3a4'}, turquoise:{accent:'#36a9a4',accent2:'#69d4c8',danger:'#285650',line:'#285953',card:'#163733',cardHover:'#1d4542',panel:'#0e2422',input:'#091614',bg:'#071211',text:'#e8fffc',dim:'#b8ded8',muted:'#7eaaa4',success:'#91c6a0'} };
  const hexRgb = v => { const hex=String(v||'').replace('#',''); return /^[0-9a-f]{6}$/i.test(hex)?`${parseInt(hex.slice(0,2),16)},${parseInt(hex.slice(2,4),16)},${parseInt(hex.slice(4,6),16)}`:'199,46,73'; };
  function applyTheme(name) {
    state.theme = THEMES[name] ? name : 'red';
    const t = THEMES[state.theme], r = document.documentElement;
    Object.entries(t).forEach(([k,v]) => {
      const c = k === 'accent2' ? 'accent-2' : k.replace(/[A-Z]/g, m => `-${m.toLowerCase()}`);
      r.style.setProperty(`--${c}`, v);
    });
    r.style.setProperty('--accent-rgb', hexRgb(t.accent));
    r.style.setProperty('--accent-2-rgb', hexRgb(t.accent2));
    document.documentElement.dataset.theme = state.theme;
    storage.set('sb3-theme', state.theme);
    api()?.save_theme?.(state.theme);
    document.querySelectorAll('[data-theme]').forEach(b => b.classList.toggle('active', b.dataset.theme === state.theme));
  }

  // ═════ [05-UI_HELPERS] ═════════════════════════════════════════
  // toast, showScreen, setMembershipBusy, setLoginBusy, setHasSavedSession, setAvatar, setUserCount
  // ══════════════════════════════════════════════════════════════
  function toast(m) {
    const el = $('toast'); el.textContent = translated(m); el.classList.add('show');
    clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove('show'), 2400);
  }
  function showScreen(name) {
    state.screen = name;
    $('splash-screen').hidden = name !== 'splash';
    $('auth-screen').hidden = !['login','membership','update'].includes(name);
    $('dashboard').hidden = name !== 'main';
    $('login-panel').hidden = name !== 'login';
    $('membership-panel').hidden = name !== 'membership';
    $('update-panel').hidden = name !== 'update';
  }
  function setMembershipBusy(busy, message = '') {}
  function setLoginBusy(busy) {
    const button = $('login-button');
    if (button) button.disabled = Boolean(busy);
    const status = $('auth-status');
    if (status) status.textContent = busy ? translated('Checking your Discord account…') : '';
  }
  function setHasSavedSession(value) { state.hasSavedSession = Boolean(value); }
  function setAvatar(url, user = {}) {
    state.user = user; state.avatar = url || '';
    const img = $('account-avatar'), mi = $('menu-avatar'), fb = $('account-initials'), menuFb = $('menu-initials');
    const n = user.global_name || user.username || 'SB';
    fb.textContent = initials(n);
    menuFb.textContent = initials(n);
    $('menu-name').textContent = text(n, translated('Discord user'));
    $('menu-handle').textContent = (user.username && user.username !== n) ? `@${user.username}` : '';
    const fallback = () => { img.hidden = true; mi.hidden = true; fb.hidden = false; menuFb.hidden = false; };
    if (url) {
      img.onerror = fallback;
      mi.onerror = () => { mi.hidden = true; menuFb.hidden = false; };
      img.onload = () => { img.hidden = false; fb.hidden = true; };
      mi.onload = () => { mi.hidden = false; menuFb.hidden = true; };
      img.src = url; mi.src = url; img.hidden = false; mi.hidden = false;
      fb.hidden = true; menuFb.hidden = true;
    } else fallback();
  }
  function setUserCount(value) {
    if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) return;
    state.userCount = value;
    const element = $('settings-user-count-value');
    if (element) element.textContent = value.toLocaleString(activeLocale);
  }

  // ═════ [06-LIBRARY_QUEUE] ══════════════════════════════════════
  // renderGames, addQueue, formatElapsed, tickRunningTimers, renderQueue, setGames
  // ══════════════════════════════════════════════════════════════
  function renderGames() {
    const grid = $('game-grid'), q = state.query.trim().toLowerCase();
    const src = q ? state.games : state.games.filter(x => x.hasIcon);
    const f = src.filter(x => `${x.name} ${x.id} ${x.platform||''}`.toLowerCase().includes(q));
    const end = Math.min(f.length, (state.page+1)*state.pageSize);
    grid.replaceChildren();
    if (!state.games.length) {
      for (let i=0;i<6;i++){const s=document.createElement('div');s.className='skeleton';grid.append(s)}
      return;
    }
    if (!f.length) {
      const e = document.createElement('div'); e.className='empty-queue'; e.textContent=translated('No games match your search.');
      grid.append(e); return;
    }
    f.slice(0, end).forEach(game => {
      const c = document.createElement('article'); c.className='game-card';
      const ic = document.createElement('div'); ic.className='game-icon'; ic.textContent = initials(game.name);
      if (game.icon) {
        const im = document.createElement('img'); im.src = game.icon; im.alt = '';
        im.onerror = () => { game.hasIcon=false; if (q) { im.remove(); } else { c.remove(); } };
        ic.replaceChildren(im);
      }
      const t = document.createElement('h3'); t.textContent = text(game.name, translated('Game'));
      const m = document.createElement('p'); m.textContent = text(game.platform, translated('Verified PC launcher'));
      const b = document.createElement('button'); b.className='primary-button'; b.type='button'; b.textContent=translated('Add');
      b.onclick = () => { api()?.add_to_queue?.(String(game.id)); addQueue(game); };
      c.append(ic, t, m, b); grid.append(c);
    });
    $('library-count').textContent = translated(`Showing ${end.toLocaleString()} of ${f.length.toLocaleString()}`);
    $('load-more').hidden = end >= f.length;
  }
  function addQueue(game) {
    if (state.queue.some(x => String(x.id) === String(game.id))) return toast('Already in queue');
    state.queue.push(game); renderQueue(); toast(`Added: ${text(game.name, 'Game')}`);
  }
  function formatElapsed(s) {
    const t = Math.max(0, Math.floor(Number(s)||0));
    return `${String(Math.floor(t/60)).padStart(2,'0')}:${String(t%60).padStart(2,'0')}`;
  }
  function tickRunningTimers() {
    state.queue.forEach(game => {
      if (!game.running) return;
      game.elapsed = (Number(game.elapsed)||0) + 1;
      const el = document.querySelector(`[data-queue-id="${String(game.id)}"] .queue-state`);
      if (el) el.textContent = translated(`Running · ${formatElapsed(game.elapsed)}`);
    });
  }
  function renderQueue() {
    const l = $('queue-list'); l.replaceChildren();
    $('queue-count').textContent = translated(`${state.queue.length} selected`);
    $('stop-all').hidden = !state.queue.length;
    if (!state.queue.length) {
      const e = document.createElement('div'); e.className='empty-queue'; e.textContent=translated('Your queue is empty.');
      l.append(e); return;
    }
    state.queue.forEach(game => {
      const r = document.createElement('div'); r.className='queue-item'; r.dataset.queueId = String(game.id);
      const info = document.createElement('div'); info.className='queue-info';
      const n = document.createElement('strong'); n.textContent = text(game.name, translated('Game'));
      const m = document.createElement('span'); m.className='queue-state';
      m.textContent = game.running ? translated(`Running · ${formatElapsed(game.elapsed)}`) : translated('Ready');
      info.append(n, m);
      const run = document.createElement('button');
      run.className = `queue-action${game.running ? ' stop' : ''}`;
      run.textContent = translated(game.running ? 'Stop' : 'Run');
      run.onclick = () => {
        const b = api();
        if (game.running) {
          b?.stop_quest?.(String(game.id)); game.running=false; game.elapsed=0;
        } else {
          const s = b?.run_quest?.(String(game.id));
          if (s === false) return;
          game.running = true; game.elapsed = 0;
        }
        renderQueue();
      };
      const rm = document.createElement('button');
      rm.className='remove-action'; rm.textContent='×';
      rm.onclick = () => {
        api()?.remove_from_queue?.(String(game.id));
        state.queue = state.queue.filter(x => String(x.id) !== String(game.id));
        renderQueue();
      };
      r.append(info, run, rm); l.append(r);
    });
  }
  function setGames(games) {
    state.games = (Array.isArray(games) ? games : []).map(g => ({
      id: g.id,
      name: g.name || g._public_name,
      platform: g.platform || g._platforms?.[0],
      icon: g.icon || g.icon_url,
      hasIcon: g.has_icon !== false && Boolean(g.icon || g.icon_url),
    }));
    state.page = 0; renderGames();
  }

  // ═════ [07-BOOTSTRAP] ══════════════════════════════════════════
  // bootstrap()
  // ══════════════════════════════════════════════════════════════
  function bootstrap(data) {
    if (!data) return;
    state.hasSavedSession = Boolean(data.has_saved_session ?? data.authenticated);
    if (data.theme && THEMES[data.theme]) applyTheme(data.theme);
    if (data.version) {
      $('version-text').textContent = `v${data.version}`;
      $('brand-version').textContent = `v${data.version}`;
      $('auth-version').textContent = `v${data.version}`;
      $('current-version').textContent = `v${data.version}`;
    }
    setUserCount(data.user_count);
    if (data.games) setGames(data.games);
    if (data.queue) { state.queue = data.queue; renderQueue(); }
    setAvatar(data.avatar, data.user || {});
  }

  // ═════ [08-HEALTH_CHECK] ═══════════════════════════════════════
  // health check system + membership polling + updates
  // ══════════════════════════════════════════════════════════════
  let healthInFlight = null;
  let healthRequestGeneration = 0;
  let membershipPollingActive = false;
  const AUTH_CHECK_TIMEOUT_MS = 20000;
  const STARTUP_SPLASH_MS = 2500;
  const startupStartedAt = performance.now();
  let bootstrapReady = false;
  let startupReleased = false;
  let startupMinDurationElapsed = false;
  let startupHealthResolved = false;
  let startupReleaseTimer = null;
  let pendingHealth = null;

  function resetToLoginAfterTimeout() {
    showScreen(state.hasSavedSession ? 'main' : 'login');
    const status = $('auth-status');
    if (status) status.textContent = translated('The sign-in check timed out. Your session was kept. Please retry.');
    toast('Sign-in check timed out. Your session was kept.');
  }
  function applyHealth(r) {
    if (!r || r.status === 'hold' || r.status === 'splash') return;
    if (state.screen === 'splash' && !startupReleased) {
      pendingHealth = r;
      if (startupMinDurationElapsed) releaseStartupWithHealth();
      return;
    }
    if (r.status === 'timeout') {
      const firstCheckTimedOut = !startupHealthResolved;
      startupHealthResolved = true;
      if (state.hasSavedSession && (firstCheckTimedOut || state.screen === 'membership')) {
        showScreen('membership');
        setMembershipBusy(false, 'Could not check membership. Please try again.');
      } else {
        resetToLoginAfterTimeout();
      }
      return;
    }
    startupHealthResolved = true;
    if (r.latest) $('new-version').textContent = `v${r.latest}`;
    if (r.status === 'update') showScreen('update');
    else if (r.status === 'membership') {
      state.hasSavedSession = true;
      showScreen('membership');
      if (membershipPollingActive && r.reason !== 'network') setMembershipBusy(true, 'Checking your server membership…');
      else if (r.reason === 'network') setMembershipBusy(false, 'Could not check membership. Please try again.');
    }
    else if (r.status === 'login') { membershipPollingActive = false; state.hasSavedSession = false; setLoginBusy(false); showScreen('login'); }
    else if (r.status === 'main') { membershipPollingActive = false; state.hasSavedSession = true; setLoginBusy(false); setMembershipBusy(false); showScreen('main'); }
  }
  function releaseStartupWithHealth() {
    if (startupReleased || !startupMinDurationElapsed || !pendingHealth) return;
    startupReleased = true;
    const result = pendingHealth;
    pendingHealth = null;
    applyHealth(result);
  }
  function scheduleStartupRelease() {
    if (!bootstrapReady || startupReleaseTimer || startupMinDurationElapsed) return;
    const delay = Math.max(0, STARTUP_SPLASH_MS - (performance.now() - startupStartedAt));
    startupReleaseTimer = setTimeout(() => {
      startupReleaseTimer = null;
      startupMinDurationElapsed = true;
      releaseStartupWithHealth();
    }, delay);
  }
  async function healthTick() {
    const b = api();
    if (!b?.health_check || healthInFlight || !['splash','login','membership','main','update'].includes(state.screen)) return;
    if (state.screen === 'membership' && !membershipPollingActive) return;
    const request = { generation: healthRequestGeneration };
    healthInFlight = request;
    let timeoutId;
    try {
      const result = await Promise.race([
        b.health_check(true),
        new Promise(resolve => { timeoutId = setTimeout(() => resolve({ status: 'timeout' }), AUTH_CHECK_TIMEOUT_MS); }),
      ]);
      if (request.generation === healthRequestGeneration) applyHealth(result);
    }
    catch (e) { console.warn('Health check failed:', e); }
    finally {
      if (timeoutId) clearTimeout(timeoutId);
      if (healthInFlight === request) healthInFlight = null;
    }
  }
  function cancelHealthChecks() {
    healthRequestGeneration += 1;
    pendingHealth = null;
    healthInFlight = null;
  }
  function beginMembershipPolling(openServer = false) {
    const bridge = api();
    if (!bridge?.health_check) { toast('Bridge not ready.'); return; }
    cancelHealthChecks();
    membershipPollingActive = true;
    setMembershipBusy(true, 'Checking your server membership…');
    if (openServer) {
      try { bridge.open_support?.(); }
      catch (e) { toast(e?.message || 'Membership check failed'); }
    }
    healthTick();
  }
  async function checkUpdates() {
    const s = $('settings-update-status');
    const button = $('check-updates');
    s.textContent = translated('Checking for updates…');
    button.disabled = true;
    try {
      const r = await api()?.check_updates?.();
      if (r?.status === 'update') {
        $('settings-modal').hidden = true;
        applyHealth(r);
      } else if (r?.status === 'up_to_date') s.textContent = translated('You are up to date.');
      else s.textContent = translated('Could not check for updates.');
    } catch (_e) { s.textContent = translated('Could not check for updates.'); }
    finally { button.disabled = false; }
  }
  function showSupport() { $('support-modal').hidden = false; $('account-menu').hidden = true; }

  // ═════ [09-BADGE_STATE] ════════════════════════════════════════
  // badgeSelection + كل متغيرات نظام الشارات + badgeRafId
  // ══════════════════════════════════════════════════════════════
  const badgeSelection = { variety: null, time: null, hypesquad: null };
  let badgeLoggedIn = false;
  let badgeRunning = false;
  let badgeScanData = null;
  let badgeScanInProgress = false;
  let badgePlan = [];
  let badgePlanSeconds = 0;
  let badgeOverallStartedAt = 0;
  let badgeOverallDeadline = 0;
  let badgeCountdownTicker = null;
  let badgeConfirmationSelection = null;
  let badgeConfirmationEstimateRequest = 0;
  let badgeRunSnapshot = null;
  let badgeRunSummary = null;
  let badgeRafId = null;

  // ═════ [10-BADGE_ERROR_MODAL] ══════════════════════════════════
  // BADGE_ERROR_MESSAGES + classifyBadgeError + friendlyBadgeError
  // + showBadgeErrorModal + closeBadgeErrorModal + copyBadgeErrorDetails
  // ══════════════════════════════════════════════════════════════
  const BADGE_ERROR_MESSAGES = {
    en: {
      missing_auth: 'No Discord session found. Please sign in to Discord Web again.',
      unauthorized: 'Discord rejected the session (401). Browser fingerprint does not match. Sign out, then sign in again.',
      forbidden: 'Discord blocked the request (403). Cloudflare protection. Wait 5 minutes and try again.',
      rate_limit: 'Too many requests (Rate Limit). Wait 10 minutes before trying again.',
      analytics: 'Discord did not return the analytics token. Enable "Use data to personalize my Discord experience" in Discord Privacy settings.',
      sp_empty: 'Browser fingerprint (Super Properties) is empty. Sign out and sign in to Discord Web again.',
      fp_empty: 'Browser fingerprint (Fingerprint) is empty. Sign out and sign in to Discord Web again.',
      no_games: 'Game library not loaded yet. Wait a few seconds and try again.',
      hypesquad: 'Failed to set HypeSquad. Check that you can join from Discord settings.',
      partial: 'Some sections failed to complete. Review the section details below.',
      unknown: 'Unexpected error while sending badges. See technical details below.'
    },
    ar: {
      missing_auth: 'لم يتم العثور على جلسة Discord صالحة. أعد تسجيل الدخول إلى Discord Web.',
      unauthorized: 'رفض ديسكورد الجلسة (401). بصمة المتصفح لا تطابق الجلسة. سجّل الخروج ثم أعد تسجيل الدخول.',
      forbidden: 'ديسكورد رفض الطلب (403) بسبب حماية Cloudflare. انتظر 5 دقائق وحاول مجدداً.',
      rate_limit: 'تجاوزت حد الطلبات (Rate Limit). انتظر 10 دقائق قبل المحاولة.',
      analytics: 'لم يعطِ ديسكورد مفتاح التحليلات. فعّل "Use data to personalize my Discord experience" من إعدادات الخصوصية.',
      sp_empty: 'البصمة (Super Properties) فارغة. سجّل الخروج ثم أعد تسجيل الدخول إلى Discord Web.',
      fp_empty: 'بصمة المتصفح (Fingerprint) فارغة. سجّل الخروج ثم أعد تسجيل الدخول إلى Discord Web.',
      no_games: 'لم تُحمّل مكتبة الألعاب بعد. انتظر ثوانٍ وحاول مجدداً.',
      hypesquad: 'فشل اختيار HypeSquad. تأكد من إمكانية الانضمام من إعدادات ديسكورد.',
      partial: 'بعض الأقسام لم تكتمل. راجع تفاصيل الأقسام أدناه.',
      unknown: 'حدث خطأ غير متوقع أثناء إرسال الشارات. راجع التفاصيل التقنية أدناه.'
    }
  };
  function classifyBadgeError(summary) {
    const err = String(summary.error || '').toLowerCase();
    const diag = summary.diagnostics || {};
    if (err.includes('missing_auth') || err.includes('not_authenticated')) return 'missing_auth';
    if (err.includes('401') || err.includes('unauthorized')) return 'unauthorized';
    if (err.includes('403') || err.includes('forbidden')) return 'forbidden';
    if (err.includes('429') || err.includes('rate limit')) return 'rate_limit';
    if (err.includes('analytics_token')) return 'analytics';
    if (err.includes('hypesquad')) return 'hypesquad';
    if (err === 'partial' || err.includes('partial')) return 'partial';
    if (err.includes('no games are available') || err.includes('no_games') || (diag.games_loaded === 0 && err)) return 'no_games';
    if (diag.sp_len === 0) return 'sp_empty';
    if (diag.fp_len === 0) return 'fp_empty';
    return 'unknown';
  }
  function friendlyBadgeError(summary) {
    const lang = activeLocale === 'ar' ? 'ar' : 'en';
    const key = classifyBadgeError(summary);
    return (BADGE_ERROR_MESSAGES[lang] && BADGE_ERROR_MESSAGES[lang][key]) || BADGE_ERROR_MESSAGES[lang].unknown;
  }
  function showBadgeErrorModal(summary) {
    const modal = $('badge-error-modal');
    if (!modal) return;
    const isPartial = summary.status === 'partial' && summary.error === 'partial';
    const title = $('badge-error-title');
    if (title) title.textContent = translated(isPartial ? 'Partially Completed' : 'Badge Submission Failed');
    const detailsLabel = $('badge-error-details-label');
    if (detailsLabel) detailsLabel.textContent = translated('Technical details');
    const copyBtn = $('copy-badge-error');
    if (copyBtn) copyBtn.textContent = translated('Copy');
    const dismissBtn = $('badge-error-dismiss');
    if (dismissBtn) dismissBtn.textContent = translated('OK');
    const message = $('badge-error-message');
    if (message) message.textContent = friendlyBadgeError(summary);

    const lines = [];
    if (summary.status) lines.push(`status: ${summary.status}`);
    if (summary.error_stage) lines.push(`stage: ${summary.error_stage}`);
    if (summary.error) lines.push(`error: ${summary.error}`);
    if (summary.diagnostics) {
      lines.push('--- diagnostics ---');
      for (const [k, v] of Object.entries(summary.diagnostics)) {
        lines.push(`  ${k}: ${v}`);
      }
    }
    if (summary.sections && Object.keys(summary.sections).length) {
      lines.push('--- sections ---');
      for (const [type, s] of Object.entries(summary.sections)) {
        lines.push(`  ${type}: completed=${s.completed ?? 0}/${s.requested ?? 0} state=${s.state ?? '?'}`);
      }
    }
    const details = $('badge-error-details');
    if (details) details.textContent = lines.join('\n');
    modal.hidden = false;
  }
  function closeBadgeErrorModal() {
    const modal = $('badge-error-modal');
    if (modal) modal.hidden = true;
  }
  async function copyBadgeErrorDetails() {
    const message = $('badge-error-message')?.textContent || '';
    const details = $('badge-error-details')?.textContent || '';
    const full = `SB3 Badge Error\n${'='.repeat(30)}\n${message}\n\n${'='.repeat(30)}\n${details}`;
    const copyBtn = $('copy-badge-error');
    try {
      await navigator.clipboard.writeText(full);
      if (copyBtn) {
        const old = copyBtn.textContent;
        copyBtn.textContent = '✓';
        setTimeout(() => copyBtn.textContent = old, 1500);
      }
      toast('Copied to clipboard');
    } catch (e) {
      const ta = document.createElement('textarea');
      ta.value = full;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); toast('Copied'); } catch (_) {}
      ta.remove();
    }
  }

  // ═════ [11-BADGE_META_CONFIRM] ═════════════════════════════════
  // updateBadgeMeta, badgeSelectionEntries, badgeCompletionRequests,
  // renderBadgeConfirmation, showBadgeConfirmation, cancelBadgeConfirmation
  // ══════════════════════════════════════════════════════════════
  function updateBadgeMeta(section) {
    const meta = $(section + '-meta'); if (!meta) return;
    const sel = badgeSelection[section];
    if (!sel) {
      meta.textContent = translated(section === 'variety' ? '0 games' : section === 'time' ? '0 hrs' : 'None');
      return;
    }
    if (section === 'variety') meta.textContent = translated(sel.value + ' games');
    else if (section === 'time') meta.textContent = translated(parseInt(sel.value, 10).toLocaleString() + ' hrs');
    else meta.textContent = sel.name;
  }
  function badgeSelectionEntries(selection) {
    if (!selection) return [];
    const entries = [];
    if (selection.variety) {
      const requested = Number(selection.variety.value);
      const earned = earnedBadgeValue('variety');
      entries.push({ type: 'variety', label: 'Game Variety', selected: selection.variety.name || selection.variety.value, requested, earned, requestNow: requested > earned ? requested - earned : requested, unit: 'games' });
    }
    if (selection.time) {
      const requested = Number(selection.time.value);
      const earned = earnedBadgeValue('time');
      entries.push({ type: 'time', label: 'Game Time', selected: selection.time.name || selection.time.value, requested, earned, requestNow: requested > earned ? requested - earned : requested, unit: 'hrs' });
    }
    if (selection.hypesquad) entries.push({ type: 'hypesquad', label: 'HypeSquad', selected: selection.hypesquad.name || selection.hypesquad.value, requested: 1, earned: 0, requestNow: 1, unit: 'badge' });
    return entries;
  }
  function badgeCompletionRequests(selection) {
    return badgeSelectionEntries(selection).map(item => ({
      type: item.type,
      value: item.type === 'hypesquad' ? selection.hypesquad.value : parseInt(selection[item.type].value, 10),
      earned: item.earned,
    }));
  }
  function renderBadgeConfirmation(plan = null, estimatePending = false) {
    const list = $('badge-confirm-items');
    if (!list) return;
    list.replaceChildren();
    const estimates = new Map((Array.isArray(plan) ? plan : []).map(item => [item.type, Number(item.estimated_seconds) || 0]));
    badgeSelectionEntries(badgeConfirmationSelection).forEach(item => {
      const row = document.createElement('div');
      row.className = 'badge-confirm-row';
      const label = document.createElement('span');
      label.textContent = translated(item.label);
      const value = document.createElement('strong');
      const planned = Array.isArray(plan) ? plan.find(entry => entry.type === item.type) : null;
      value.textContent = item.type === 'hypesquad'
        ? translated(item.selected)
        : planned
          ? `${formatBadgeAmount(item.requested)} ${translated(item.unit)} · ${translated('Remaining to submit:')} ${formatBadgeAmount(planned.requested)} ${translated(item.unit)}`
          : `${formatBadgeAmount(item.requested)} ${translated(item.unit)}`;
      const duration = document.createElement('small');
      duration.className = 'badge-confirm-duration';
      duration.textContent = `${translated('Estimated duration:')} ${plan ? formatBadgeDuration(estimates.get(item.type) || 0) : translated(estimatePending ? 'Calculating…' : 'Unavailable')}`;
      row.append(label, value, duration);
      list.append(row);
    });
    const total = $('badge-confirm-total-time');
    if (total) {
      total.textContent = plan
        ? formatBadgeDuration(plan.reduce((sum, item) => sum + (Number(item.estimated_seconds) || 0), 0))
        : translated(estimatePending ? 'Calculating…' : 'Unavailable');
    }
    const confirm = $('badge-confirm-submit');
    if (confirm) confirm.disabled = estimatePending;
  }
  function showBadgeConfirmation() {
    if (badgeRunning) return;
    badgeConfirmationSelection = {
      variety: badgeSelection.variety ? { ...badgeSelection.variety } : null,
      time: badgeSelection.time ? { ...badgeSelection.time } : null,
      hypesquad: badgeSelection.hypesquad ? { ...badgeSelection.hypesquad } : null,
    };
    if (!badgeSelectionEntries(badgeConfirmationSelection).length) {
      showBadgeInlineError('Please select at least one badge');
      return;
    }
    const panel = $('badges-select-panel');
    panel.classList.add('badge-confirming');
    $('badge-confirm-panel').hidden = false;
    $('badges-status').hidden = true;
    $('badges-action-btn').parentElement.hidden = true;
    $('badges-progress-area').hidden = true;
    $('badge-results-area').hidden = true;
    const requestId = ++badgeConfirmationEstimateRequest;
    renderBadgeConfirmation(null, true);
    const bridge = api();
    if (!bridge?.estimate_badge_completion) { renderBadgeConfirmation(null, false); return; }
    Promise.resolve().then(() => bridge.estimate_badge_completion({ sections: badgeCompletionRequests(badgeConfirmationSelection) }))
      .then(response => {
        if (requestId !== badgeConfirmationEstimateRequest || !badgeConfirmationSelection) return;
        renderBadgeConfirmation(response?.ok ? response.plan : null, false);
      })
      .catch(() => {
        if (requestId === badgeConfirmationEstimateRequest && badgeConfirmationSelection) renderBadgeConfirmation(null, false);
      });
  }
  function cancelBadgeConfirmation() {
    badgeConfirmationEstimateRequest += 1;
    badgeConfirmationSelection = null;
    $('badge-confirm-panel').hidden = true;
    $('badges-select-panel').classList.remove('badge-confirming');
    $('badges-status').hidden = false;
    $('badges-action-btn').parentElement.hidden = false;
    $('badges-progress-area').hidden = true;
    $('badge-results-area').hidden = !badgeRunSnapshot;
    $('badge-confirm-submit').disabled = false;
    updateBadgesStatus();
  }

  // ═════ [12-BADGE_PROGRESS_RENDER] ══════════════════════════════
  // renderBadgeProgressSections
  // ══════════════════════════════════════════════════════════════
  function renderBadgeProgressSections() {
    const list = $('badge-progress-sections');
    if (!list) return;
    list.replaceChildren();
    badgeSelectionEntries(badgeRunSnapshot).forEach(item => {
      const result = badgeRunSummary?.sections?.[item.type] || {};
      const requested = Math.max(0, Number(result.requested ?? item.requestNow ?? item.requested) || 0);
      const completed = Math.max(0, Math.min(requested, Number(result.completed) || 0));
      const remaining = Math.max(0, requested - completed);
      const unit = translated(result.unit || item.unit);
      const row = document.createElement('div');
      row.className = 'badge-result-row';
      const title = document.createElement('strong');
      title.className = 'badge-result-title';
      title.textContent = translated(item.label);
      const choice = document.createElement('span');
      choice.className = 'badge-result-choice';
      choice.textContent = item.type === 'hypesquad'
        ? translated(item.selected)
        : `${formatBadgeAmount(item.requested)} ${translated(item.unit)}`;
      const count = document.createElement('span');
      count.className = 'badge-result-count';
      count.textContent = `${translated('Successfully submitted:')} ${formatBadgeAmount(completed)} / ${formatBadgeAmount(requested)} ${unit}`;
      const pending = document.createElement('span');
      pending.className = 'badge-result-remaining';
      pending.textContent = `${translated('Remaining:')} ${formatBadgeAmount(remaining)} ${unit}`;
      row.append(title, choice, count, pending);
      list.append(row);
    });
  }

  // ═════ [13-BADGE_INLINE_APPLY] ═════════════════════════════════
  // showBadgeInlineError, showBadgeLoginError, earnedBadgeValue, applyBadgeCompletionState
  // ══════════════════════════════════════════════════════════════
  function showBadgeInlineError(message) {
    const status = $('badges-status');
    if (!status) return;
    status.classList.add('error');
    status.textContent = translated(message);
  }
  function showBadgeLoginError(message) {
    const status = $('badges-login-status');
    if (!status) return;
    status.hidden = false;
    status.textContent = translated(message);
  }
  function earnedBadgeValue(section) {
    if (!badgeScanData?.ok) return 0;
    return Math.max(0, Number(badgeScanData[section]?.earned) || 0);
  }
  function applyBadgeCompletionState(data) {
    if (!data?.ok) return;
    badgeScanData = data;
    ['variety', 'time'].forEach(section => {
      const group = document.querySelector(`.badge-group[data-section="${section}"]`);
      if (!group) return;
      const earned = earnedBadgeValue(section);
      const progress = $(`${section}-earned`);
      if (progress) {
        const unit = section === 'time' ? (activeLocale === 'ar' ? 'ساعة' : 'hours') : translated('games');
        progress.textContent = `${translated('Completed:')} ${formatBadgeAmount(earned)} ${unit}`;
      }
      group.querySelectorAll('.badge-tile').forEach(tile => {
        const completed = Number(tile.dataset.value) <= earned;
        tile.disabled = completed;
        tile.classList.toggle('completed', completed);
        let label = tile.querySelector('.badge-completed-label');
        if (completed && !label) {
          label = document.createElement('span');
          label.className = 'badge-completed-label';
          label.textContent = translated('Completed');
          tile.append(label);
        } else if (!completed && label) label.remove();
        if (completed) {
          tile.classList.remove('selected');
          tile.title = translated('Completed');
          if (badgeSelection[section]?.value === tile.dataset.value) badgeSelection[section] = null;
        } else {
          tile.removeAttribute('title');
        }
      });
      const input = $(`${section}-custom-input`);
      const add = group.querySelector('[data-custom-add]');
      if (input) input.disabled = false;
      if (add) add.disabled = false;
    });
    const house = String(data.hypesquad || '');
    const group = document.querySelector('.badge-group[data-section="hypesquad"]');
    if (group) group.querySelectorAll('.badge-tile').forEach(tile => {
      const completed = Boolean(house) && tile.dataset.value === house;
      tile.disabled = completed;
      tile.classList.toggle('completed', completed);
      let label = tile.querySelector('.badge-completed-label');
      if (completed && !label) {
        label = document.createElement('span');
        label.className = 'badge-completed-label';
        label.textContent = translated('Completed');
        tile.append(label);
      } else if (!completed && label) label.remove();
      if (completed) {
        tile.classList.remove('selected');
        tile.title = translated('Completed');
        if (badgeSelection.hypesquad?.value === tile.dataset.value) badgeSelection.hypesquad = null;
      } else tile.removeAttribute('title');
    });
    ['variety', 'time', 'hypesquad'].forEach(updateBadgeMeta);
    updateBadgesStatus();
  }

  // ═════ [14-BADGE_CUSTOM_TILES_CAROUSELS] ══════════════════════
  // addCustomBadge, bindBadgeTiles, setupBadgeCarousels
  // ══════════════════════════════════════════════════════════════
  function addCustomBadge(section) {
    const group = document.querySelector(`.badge-group[data-section="${section}"]`);
    const input = $(`${section}-custom-input`);
    if (!group || !input || badgeRunning) return;
    const value = Number(input.value);
    const minimum = Number(input.min);
    if (!Number.isSafeInteger(value) || value < minimum) {
      showBadgeInlineError('Enter a valid positive whole number.');
      input.focus();
      return;
    }
    if (!badgeScanData?.ok) {
      showBadgeInlineError('Badge scan is still running. Try again.');
      input.focus();
      return;
    }
    group.querySelectorAll('.badge-tile.selected').forEach(tile => tile.classList.remove('selected'));
    badgeSelection[section] = { value: String(value), name: String(value) };
    input.value = '';
    const panel = $(`${section}-custom-panel`);
    const trigger = group.querySelector('[data-custom-section]');
    if (panel) panel.hidden = true;
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
    updateBadgeMeta(section);
    updateBadgesStatus();
  }
  function bindBadgeTiles() {
    document.querySelectorAll('.badge-group').forEach(group => {
      const section = group.dataset.section;
      group.querySelectorAll('.badge-tile').forEach(tile => {
        tile.addEventListener('click', () => {
          if (tile.classList.contains('selected')) {
            tile.classList.remove('selected');
            badgeSelection[section] = null;
          } else {
            group.querySelectorAll('.badge-tile.selected').forEach(t => t.classList.remove('selected'));
            tile.classList.add('selected');
            badgeSelection[section] = {
              value: tile.dataset.value,
              name: tile.querySelector('.badge-name')?.textContent || tile.dataset.value,
            };
          }
          updateBadgeMeta(section);
          updateBadgesStatus();
        });
      });
    });
    document.querySelectorAll('[data-custom-section]').forEach(button => {
      button.addEventListener('click', () => {
        const section = button.dataset.customSection;
        const group = button.closest('.badge-group');
        const panel = $(`${section}-custom-panel`);
        if (!group || !panel || badgeRunning) return;
        panel.hidden = !panel.hidden;
        button.setAttribute('aria-expanded', String(!panel.hidden));
        if (!panel.hidden) $(`${section}-custom-input`)?.focus();
      });
    });
    document.querySelectorAll('[data-custom-add]').forEach(button => {
      button.addEventListener('click', () => addCustomBadge(button.dataset.customAdd));
    });
    document.querySelector('[data-time-increment]')?.addEventListener('click', () => {
      const input = $('time-custom-input');
      if (input) input.value = String((Number(input.value) || 0) + 1);
    });
    document.querySelectorAll('.badge-custom-input').forEach(input => input.addEventListener('keydown', event => {
      if (event.key === 'Enter') {
        event.preventDefault();
        addCustomBadge(input.id.startsWith('variety-') ? 'variety' : 'time');
      }
    }));
  }
  function setupBadgeCarousels() {
    document.querySelectorAll('.badge-row-wrapper').forEach(wrapper => {
      const row = wrapper.querySelector('.badge-row');
      const leftBtn = wrapper.querySelector('.badge-nav-left');
      const rightBtn = wrapper.querySelector('.badge-nav-right');
      if (!row || !leftBtn || !rightBtn) return;
      if (row.classList.contains('badge-row-3')) return;

      let lastX = null;
      const update = cx => {
        if (cx === null) { leftBtn.classList.remove('visible'); rightBtn.classList.remove('visible'); return; }
        const rect = wrapper.getBoundingClientRect();
        const x = cx - rect.left;
        const zone = rect.width * 0.35;
        const rtl = getComputedStyle(row).direction === 'rtl';
        const maxScroll = Math.max(0, row.scrollWidth - row.clientWidth);
        const position = Math.max(0, Math.min(maxScroll, rtl ? -row.scrollLeft : row.scrollLeft));
        const canPrevious = position > 2;
        const canNext = position < maxScroll - 2;
        const previousZone = rtl ? x > rect.width - zone : x < zone;
        const nextZone = rtl ? x < zone : x > rect.width - zone;
        if (previousZone && canPrevious) { leftBtn.classList.add('visible'); rightBtn.classList.remove('visible'); }
        else if (nextZone && canNext) { rightBtn.classList.add('visible'); leftBtn.classList.remove('visible'); }
        else { leftBtn.classList.remove('visible'); rightBtn.classList.remove('visible'); }
      };
      wrapper.addEventListener('mousemove', e => { lastX = e.clientX; update(e.clientX); });
      wrapper.addEventListener('mouseleave', () => { lastX = null; update(null); });
      row.addEventListener('scroll', () => { if (lastX !== null) update(lastX); });
      const step = () => { const t = row.querySelector('.badge-tile'); return t ? t.offsetWidth + 8 : 100; };
      leftBtn.addEventListener('click', e => { e.stopPropagation(); const rtl = getComputedStyle(row).direction === 'rtl'; row.scrollBy({ left: rtl ? step() : -step(), behavior: 'smooth' }); });
      rightBtn.addEventListener('click', e => { e.stopPropagation(); const rtl = getComputedStyle(row).direction === 'rtl'; row.scrollBy({ left: rtl ? -step() : step(), behavior: 'smooth' }); });
    });
  }

  // ═════ [15-BADGE_STATUS_SCAN] ══════════════════════════════════
  // updateBadgesStatus, updateBadgesUserInfo, scanAccountBadges
  // ══════════════════════════════════════════════════════════════
  function updateBadgesStatus() {
    const count = [badgeSelection.variety, badgeSelection.time, badgeSelection.hypesquad].filter(Boolean).length;
    const status = $('badges-status');
    const button = $('badges-action-btn');
    if (!status || !button) return;
    if (badgeRunning) { button.disabled = false; return; }
    button.disabled = count === 0;
    status.classList.remove('error');
    status.textContent = translated(count === 0 ? 'Select at least one badge to start.' : `Ready: ${count} section(s) selected.`);
  }
  function updateBadgesUserInfo() {
    const user = state.user || {};
    const name = user.global_name || user.username || translated('User');
    const handle = user.username ? '@' + user.username : '';
    const ne = $('badges-user-name'), he = $('badges-user-handle'), ae = $('badges-user-avatar');
    if (ne) ne.textContent = name;
    if (he) he.textContent = handle;
    if (ae && state.avatar) ae.src = state.avatar;
  }
  async function scanAccountBadges(manual = false) {
    if (badgeScanInProgress) return;
    badgeScanInProgress = true;
    const previousScan = badgeScanData;
    if (!previousScan?.ok) badgeScanData = null;
    const refreshButton = $('refresh-badges');
    if (refreshButton) {
      refreshButton.disabled = true;
      refreshButton.setAttribute('aria-busy', 'true');
      refreshButton.title = translated('Refreshing…');
    }
    if (manual) {
      const status = $('badges-status');
      if (status) { status.classList.remove('error'); status.textContent = translated('Refreshing…'); }
    }
    document.querySelectorAll('.badge-tile, .badge-custom-input, .badge-custom-add').forEach(control => { control.disabled = true; });
    let completed = false;
    let scanError = null;
    try {
      const bridge = api();
      if (!bridge?.check_account_badges) { scanError = 'Bridge not ready.'; showBadgeInlineError(scanError); return; }
      const result = await bridge.check_account_badges();
      if (result?.ok) { applyBadgeCompletionState(result); completed = true; }
      else { scanError = 'Scan failed: ' + (result?.error || 'unknown'); showBadgeInlineError(scanError); }
    } catch (e) {
      scanError = 'Scan failed: ' + (e?.message || String(e));
      showBadgeInlineError(scanError);
    } finally {
      badgeScanInProgress = false;
      if (!completed && previousScan?.ok) applyBadgeCompletionState(previousScan);
      if (scanError) showBadgeInlineError(scanError);
      if (refreshButton) {
        refreshButton.disabled = false;
        refreshButton.removeAttribute('aria-busy');
        refreshButton.title = translated('Refresh badge progress');
      }
    }
  }

  // ═════ [16-BADGE_PANELS_LOGIN] ═════════════════════════════════
  // showBadgeLoginPanel, showBadgeSelectPanel, showBadges, loginDiscordWeb, onBadgeLoginResult
  // ══════════════════════════════════════════════════════════════
  function showBadgeLoginPanel() {
    badgeLoggedIn = false;
    $('refresh-badges').hidden = true;
    $('badges-login-panel').hidden = false;
    $('badges-select-panel').hidden = true;
    const error = $('badges-login-status');
    if (error) { error.hidden = true; error.textContent = ''; }
  }
  function showBadgeSelectPanel() {
    badgeLoggedIn = true;
    $('refresh-badges').hidden = false;
    $('badges-login-panel').hidden = true;
    $('badges-select-panel').hidden = false;
    const loginError = $('badges-login-status');
    if (loginError) { loginError.hidden = true; loginError.textContent = ''; }
    updateBadgesStatus();
    setupBadgeCarousels();
    void scanAccountBadges();
  }
  function showBadges() {
    $('badges-modal').hidden = false;
    $('account-menu').hidden = true;
    updateBadgesUserInfo();
    try {
      const result = api()?.badge_login_state?.();
      if (result && typeof result.then === 'function') {
        result.then(r => { if (r?.authenticated) showBadgeSelectPanel(); else showBadgeLoginPanel(); }).catch(() => showBadgeLoginPanel());
      } else if (result?.authenticated) { showBadgeSelectPanel(); }
      else { showBadgeLoginPanel(); }
    } catch (_) { showBadgeLoginPanel(); }
  }
  async function loginDiscordWeb() {
    const btn = $('badges-login-btn'); if (!btn) return;
    const loginError = $('badges-login-status');
    if (loginError) { loginError.hidden = true; loginError.textContent = ''; }
    btn.disabled = true; btn.textContent = translated('Opening Discord login…');
    state.badgeLoginActive = true;
    document.body.classList.add('badge-login-active');
    try {
      const bridge = api();
      if (!bridge?.login_discord_web) {
        btn.disabled = false; btn.textContent = translated('Continue with Discord');
        state.badgeLoginActive = false;
        document.body.classList.remove('badge-login-active');
        showBadgeLoginError('Bridge not ready.');
        return;
      }
      const result = await bridge.login_discord_web();
      if (!result?.ok) {
        showBadgeLoginError('Login failed: ' + (result?.error || 'unknown'));
        btn.disabled = false; btn.textContent = translated('Continue with Discord');
        state.badgeLoginActive = false;
        document.body.classList.remove('badge-login-active');
      }
    } catch (e) {
      showBadgeLoginError('Login error: ' + (e?.message || e));
      btn.disabled = false; btn.textContent = translated('Continue with Discord');
      state.badgeLoginActive = false;
      document.body.classList.remove('badge-login-active');
    }
  }
  function onBadgeLoginResult(result) {
    const btn = $('badges-login-btn');
    if (btn) { btn.disabled = false; btn.textContent = translated('Continue with Discord'); }
    state.badgeLoginActive = false;
    document.body.classList.remove('badge-login-active');
    if (result?.ok) {
      showBadgeSelectPanel();
      toast('Logged in to Discord Web');
    } else {
      showBadgeLoginPanel();
      const error = result?.error || 'unknown';
      if (error === 'empty_token') showBadgeLoginError('Discord sign-in could not be confirmed. Close the Discord window and try again.');
      else if (error === 'timeout') showBadgeLoginError('Discord sign-in timed out. Finish signing in in the Discord window and try again.');
      else if (error === 'no_result_file') showBadgeLoginError('Discord login helper returned no result. Update the app and try again.');
      else if (error.startsWith('worker_exit_')) showBadgeLoginError('Discord login helper stopped unexpectedly. Update the app and try again (' + error + ')');
      else showBadgeLoginError('Login failed: ' + error);
    }
  }

  // ═════ [17-BADGE_TIMING_BUTTON] ════════════════════════════════
  // setBadgeButton, formatBadgeDuration, clearBadgeCountdown, refreshBadgeCountdown,
  // formatBadgeAmount, formatBadgePercentage
  // ══════════════════════════════════════════════════════════════
  function setBadgeButton(mode) {
    const btn = $('badges-action-btn');
    if (!btn) return;
    if (mode === 'running') {
      btn.textContent = translated('Cancel');
      btn.classList.add('cancel');
      badgeRunning = true;
      btn.disabled = false;
    } else {
      btn.textContent = translated('Start Selected Badges');
      btn.classList.remove('cancel');
      badgeRunning = false;
      btn.disabled = ![badgeSelection.variety, badgeSelection.time, badgeSelection.hypesquad].some(Boolean);
    }
  }
  function formatBadgeDuration(seconds) {
    const total = Math.max(0, Math.ceil(Number(seconds) || 0));
    const hours = Math.floor(total / 3600);
    const minutes = Math.floor((total % 3600) / 60);
    const secs = total % 60;
    return hours
      ? `${hours}:${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
      : `${minutes}:${String(secs).padStart(2, '0')}`;
  }
  function clearBadgeCountdown() {
    if (badgeCountdownTicker) clearInterval(badgeCountdownTicker);
    badgeCountdownTicker = null;
    badgePlan = [];
    badgePlanSeconds = 0;
    badgeOverallStartedAt = 0;
    badgeOverallDeadline = 0;
    const timer = $('badge-overall-timer');
    if (timer) timer.textContent = '--:--';
  }
  function refreshBadgeCountdown() {
    const overall = $('badge-overall-timer');
    if (overall && badgeOverallDeadline) {
      overall.textContent = formatBadgeDuration(Math.max(0, (badgeOverallDeadline - Date.now()) / 1000));
    }
  }
  function formatBadgeAmount(value) {
    const amount = Math.max(0, Number(value) || 0);
    return amount.toLocaleString(activeLocale === 'ar' ? 'ar' : 'en', { maximumFractionDigits: 1 });
  }
  function formatBadgePercentage(value) {
    return Math.max(0, Math.min(100, Number(value) || 0)).toLocaleString(activeLocale === 'ar' ? 'ar' : 'en', {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
    });
  }

  // ═════ [18-BADGE_SMOOTH_PROGRESS] ══════════════════════════════
  // startBadgeSmoothProgress, stopBadgeSmoothProgress, updateBadgeOverallProgress
  // ══════════════════════════════════════════════════════════════
  function startBadgeSmoothProgress() {
    if (badgeRafId) cancelAnimationFrame(badgeRafId);
    const tick = () => {
      updateBadgeOverallProgress();
      refreshBadgeCountdown();
      if (badgeRunning || badgeOverallDeadline > Date.now()) {
        badgeRafId = requestAnimationFrame(tick);
      } else {
        badgeRafId = null;
      }
    };
    badgeRafId = requestAnimationFrame(tick);
  }
  function stopBadgeSmoothProgress() {
    if (badgeRafId) {
      cancelAnimationFrame(badgeRafId);
      badgeRafId = null;
    }
  }
  function updateBadgeOverallProgress() {
    const totalSeconds = badgePlanSeconds;
    if (totalSeconds <= 0) return;
    const remaining = Math.max(0, (badgeOverallDeadline - Date.now()) / 1000);
    const elapsed = totalSeconds - remaining;
    const percentage = Math.max(0, Math.min(100, (elapsed / totalSeconds) * 100));
    const overallBar = $('badge-overall-bar');
    if (overallBar) { overallBar.max = 100; overallBar.value = percentage; }
    if ($('badge-overall-percent')) {
      $('badge-overall-percent').textContent = `${formatBadgePercentage(percentage)}%`;
    }
    const timer = $('badge-overall-timer');
    if (timer) {
      timer.textContent = formatBadgeDuration(Math.max(0, remaining));
    }
  }

  // ═════ [19-BADGE_RESET] ════════════════════════════════════════
  // resetBadgeChoices, resetBadgeRunView
  // ══════════════════════════════════════════════════════════════
  function resetBadgeChoices() {
    badgeSelection.variety = null;
    badgeSelection.time = null;
    badgeSelection.hypesquad = null;
    document.querySelectorAll('.badge-tile.selected').forEach(tile => tile.classList.remove('selected'));
    document.querySelectorAll('.badge-custom-panel').forEach(panel => { panel.hidden = true; });
    document.querySelectorAll('[data-custom-section]').forEach(button => button.setAttribute('aria-expanded', 'false'));
    const varietyInput = $('variety-custom-input');
    if (varietyInput) varietyInput.value = '';
    const timeInput = $('time-custom-input');
    if (timeInput) timeInput.value = '1';
    ['variety', 'time', 'hypesquad'].forEach(updateBadgeMeta);
  }
  function resetBadgeRunView() {
    badgeConfirmationEstimateRequest += 1;
    badgeConfirmationSelection = null;
    badgeRunSnapshot = null;
    badgeRunSummary = null;
    stopBadgeSmoothProgress();
    clearBadgeCountdown();
    const confirmation = $('badge-confirm-panel');
    if (confirmation) confirmation.hidden = true;
    const confirmationItems = $('badge-confirm-items');
    if (confirmationItems) confirmationItems.replaceChildren();
    const confirmationTotal = $('badge-confirm-total-time');
    if (confirmationTotal) confirmationTotal.textContent = translated('Calculating…');
    const selectPanel = $('badges-select-panel');
    if (selectPanel) selectPanel.classList.remove('badge-confirming', 'badge-selection-locked');
    $('badges-progress-area').hidden = true;
    $('badge-results-area').hidden = true;
    $('badges-action-btn').parentElement.hidden = false;
    const sections = $('badge-progress-sections');
    if (sections) sections.replaceChildren();
    const bar = $('badge-overall-bar');
    if (bar) { bar.max = 100; bar.value = 0; }
    const percentage = $('badge-overall-percent');
    if (percentage) percentage.textContent = `${formatBadgePercentage(0)}%`;
    const status = $('badges-status');
    if (status) status.hidden = false;
    setBadgeButton('idle');
    resetBadgeChoices();
    updateBadgesStatus();
  }

  // ═════ [20-BADGE_UPDATE_PLAN] ══════════════════════════════════
  // window.updateBadgePlan
  // ══════════════════════════════════════════════════════════════
  window.updateBadgePlan = function(plan) {
    if (!Array.isArray(plan) || !plan.length) return;
    const area = $('badges-progress-area');
    if (!area) return;
    stopBadgeSmoothProgress();
    clearBadgeCountdown();
    badgePlan = plan.slice();
    badgePlanSeconds = badgePlan.reduce((sum, item) => sum + Math.max(0, Number(item.estimated_seconds) || 0), 0);
    if (!badgeOverallStartedAt) badgeOverallStartedAt = Date.now();
    badgeOverallDeadline = Date.now() + badgePlanSeconds * 1000;
    area.hidden = false;
    $('badge-results-area').hidden = false;
    badgeRunSummary ||= { status: 'running', sections: {} };
    badgeRunSummary.sections ||= {};
    badgePlan.forEach(item => {
      const requested = Math.max(0, Number(item.requested ?? item.target) || 0);
      badgeRunSummary.sections[item.type] = {
        ...(badgeRunSummary.sections[item.type] || {}),
        type: item.type, requested, completed: 0, remaining: requested,
        executable: Math.max(0, Number(item.executable ?? item.target ?? requested) || 0),
        unit: item.unit || (item.type === 'variety' ? 'games' : item.type === 'time' ? 'hrs' : 'badge'),
        state: 'pending',
      };
    });
    const overallBar = $('badge-overall-bar');
    if (overallBar) { overallBar.max = 100; overallBar.value = 0; }
    if ($('badge-overall-label')) $('badge-overall-label').textContent = translated('Overall progress');
    if ($('badge-overall-eta-label')) $('badge-overall-eta-label').textContent = translated('Estimated time remaining');
    startBadgeSmoothProgress();
    renderBadgeProgressSections();
    updateBadgeOverallProgress();
    refreshBadgeCountdown();
  };

  // ═════ [21-BADGE_COMPLETION_START] ═════════════════════════════
  // startBadgeCompletion, cancelBadgeCompletion, onBadgeActionClick
  // ══════════════════════════════════════════════════════════════
  function startBadgeCompletion(confirmedSelection = badgeConfirmationSelection) {
    const bridge = api();
    if (!bridge?.start_badge_completion) { cancelBadgeConfirmation(); showBadgeInlineError('Bridge not ready.'); return; }
    if (!badgeLoggedIn) { cancelBadgeConfirmation(); showBadgeInlineError('Please login to Discord Web first.'); return; }
    const snapshot = confirmedSelection || badgeSelection;
    const sections = badgeCompletionRequests(snapshot);
    if (!sections.length) { showBadgeInlineError('Please select at least one badge'); return; }

    $('badge-confirm-panel').hidden = true;
    $('badges-select-panel').classList.remove('badge-confirming');
    $('badges-status').hidden = false;
    $('badges-action-btn').parentElement.hidden = false;
    badgeConfirmationSelection = null;
    stopBadgeSmoothProgress();
    clearBadgeCountdown();
    badgeOverallStartedAt = Date.now();
    badgeRunSnapshot = {
      variety: snapshot.variety ? { ...snapshot.variety } : null,
      time: snapshot.time ? { ...snapshot.time } : null,
      hypesquad: snapshot.hypesquad ? { ...snapshot.hypesquad } : null,
    };
    badgeRunSummary = { status: 'starting', sections: {} };
    badgeSelectionEntries(badgeRunSnapshot).forEach(item => {
      badgeRunSummary.sections[item.type] = {
        type: item.type,
        requested: item.requestNow ?? item.requested,
        completed: 0,
        remaining: item.requestNow ?? item.requested,
        executable: item.requested,
        unit: item.unit,
        state: 'pending',
      };
    });
    $('badges-progress-area').hidden = false;
    $('badge-results-area').hidden = false;
    $('badges-select-panel').classList.add('badge-selection-locked');
    renderBadgeProgressSections();
    updateBadgeOverallProgress();
    $('badges-status').textContent = translated('Waiting for Discord responses…');
    setBadgeButton('running');
    const actionButton = $('badges-action-btn');
    if (actionButton) actionButton.disabled = true;
    bridge.start_badge_completion({ sections }).then(response => {
      if (response && response.ok) {
        if (actionButton) actionButton.disabled = false;
        if (badgeRunning) {
          setBadgeButton('running');
          $('badges-status').textContent = translated('Badge system running…');
          toast('Badge system started');
        }
      } else {
        const err = response?.error || 'unknown';
        setBadgeButton('idle');
        $('badges-select-panel').classList.remove('badge-selection-locked');
        if (err === 'not_authenticated') badgeLoggedIn = false;
        const finalSummary = {
          status: 'failed',
          error: err,
          error_stage: 'start_request',
          diagnostics: { auth_present: badgeLoggedIn },
          sections: {},
        };
        resetBadgeRunView();
        if (err === 'not_authenticated') showBadgeLoginPanel();
        showBadgeErrorModal(finalSummary);
      }
    }).catch(err => {
      setBadgeButton('idle');
      $('badges-select-panel').classList.remove('badge-selection-locked');
      const finalSummary = {
        status: 'failed',
        error: err?.message || String(err),
        error_stage: 'start_request',
        diagnostics: {},
        sections: {},
      };
      resetBadgeRunView();
      showBadgeErrorModal(finalSummary);
    });
  }
  function cancelBadgeCompletion() {
    if (api()?.stop_badge_completion) api().stop_badge_completion();
    $('badges-action-btn').disabled = true;
    $('badges-status').textContent = translated('Waiting for Discord responses…');
  }
  function onBadgeActionClick() {
    if (badgeRunning) cancelBadgeCompletion();
    else showBadgeConfirmation();
  }

  // ═════ [22-BADGE_CALLBACKS] ════════════════════════════════════
  // window.updateBadgeProgress, window.showBadgeError, window.badgeCompletionDone
  // ══════════════════════════════════════════════════════════════
  window.updateBadgeProgress = function(update) {
    if (!update || typeof update !== 'object') return;
    const section = update.section;
    if (!section) return;
    const requested = Math.max(0, Number(update.requested ?? update.total) || 0);
    const completed = Math.max(0, Math.min(requested, Number(update.completed ?? update.sent) || 0));
    badgeRunSummary ||= { status: 'running', sections: {} };
    badgeRunSummary.status = 'running';
    badgeRunSummary.sections ||= {};
    badgeRunSummary.sections[section] = {
      ...(badgeRunSummary.sections[section] || {}),
      type: section, requested, completed,
      remaining: Math.max(0, requested - completed),
      executable: Math.max(0, Number(update.executable ?? requested) || 0),
      unit: update.unit || (section === 'variety' ? 'games' : section === 'time' ? 'hrs' : 'badge'),
      state: update.state || 'running',
    };
    const index = badgePlan.findIndex(item => item.type === section);
    const sectionEta = Math.max(0, Number(update.eta_seconds) || 0);
    const futureEta = index < 0 ? 0 : badgePlan.slice(index + 1).reduce((sum, item) => sum + Math.max(0, Number(item.estimated_seconds) || 0), 0);
    badgeOverallDeadline = Date.now() + (sectionEta + futureEta) * 1000;
    if (!badgeRafId) startBadgeSmoothProgress();
    renderBadgeProgressSections();
    updateBadgeOverallProgress();
    refreshBadgeCountdown();
  };
  window.showBadgeError = function(message) {
    const summary = {
      status: 'failed',
      error: String(message || 'unknown'),
      error_stage: 'worker_error',
      diagnostics: {},
      sections: {},
    };
    resetBadgeRunView();
    showBadgeErrorModal(summary);
  };
  window.badgeCompletionDone = function(summary) {
    summary = summary && typeof summary === 'object' ? summary : { status: 'success' };
    badgeRunSummary ||= { sections: {} };
    badgeRunSummary.sections ||= {};
    badgeRunSummary.status = summary.status || 'success';
    if (Array.isArray(summary.sections)) {
      summary.sections.forEach(result => {
        if (!result?.type) return;
        badgeRunSummary.sections[result.type] = { ...badgeRunSummary.sections[result.type], ...result };
      });
    }
    badgeRunSummary.error = summary.error || null;
    badgeRunSummary.error_stage = summary.error_stage || null;
    badgeRunSummary.diagnostics = summary.diagnostics || null;
    setBadgeButton('idle');
    $('badges-select-panel').classList.remove('badge-selection-locked');

    const allSubmitted = badgeSelectionEntries(badgeRunSnapshot).length > 0
      && badgeSelectionEntries(badgeRunSnapshot).every(item => {
        const result = badgeRunSummary.sections[item.type] || {};
        const requested = Math.max(0, Number(result.requested ?? item.requested) || 0);
        return requested > 0 && Number(result.completed) >= requested;
      });

    const showSuccessToast = badgeRunSummary.status === 'success' && allSubmitted;

    // ⚠️ حفظ الملخص قبل resetBadgeRunView
    const finalSummary = {
      status: badgeRunSummary.status,
      error: badgeRunSummary.error,
      error_stage: badgeRunSummary.error_stage,
      diagnostics: badgeRunSummary.diagnostics,
      sections: { ...badgeRunSummary.sections },
    };

    // إذا partial وما فيه error، حط error='partial' عشان تفتح نافذة الخطأ
    if (finalSummary.status === 'partial' && !finalSummary.error) {
      finalSummary.error = 'partial';
      finalSummary.error_stage = finalSummary.error_stage || 'partial_completion';
    }

    resetBadgeRunView();

    if (showSuccessToast) {
      toast(translated('Badge requests submitted successfully'));
    } else if (finalSummary.status === 'cancelled') {
      toast(translated('Request cancelled. Successfully submitted counts remain visible.'));
    } else if (finalSummary.error) {
      showBadgeErrorModal(finalSummary);
    } else {
      showBadgeErrorModal(finalSummary);
    }
  };

  // ═════ [23-ACTION_CLEAR_DATA] ══════════════════════════════════
  // action, requestClearAppDataConfirmation, closeClearAppDataConfirmation, clearAppDataAndRestart
  // ══════════════════════════════════════════════════════════════
  function action(name) {
    if (name === 'logout') { $('logout-modal').hidden = false; $('account-menu').hidden = true; }
    else if (name === 'support') showSupport();
    else if (name === 'settings') { $('settings-modal').hidden = false; $('account-menu').hidden = true; }
  }
  function requestClearAppDataConfirmation() {
    const modal = $('clear-data-confirm-modal');
    if (!modal || $('clear-cache-and-restart')?.disabled) return;
    modal.hidden = false;
    $('cancel-clear-app-data')?.focus();
  }
  function closeClearAppDataConfirmation(restoreFocus = true) {
    const modal = $('clear-data-confirm-modal');
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    if (restoreFocus) $('clear-cache-and-restart')?.focus();
  }
  async function clearAppDataAndRestart() {
    closeClearAppDataConfirmation(false);
    const button = $('clear-cache-and-restart');
    const status = $('clear-cache-status');
    if (button) button.disabled = true;
    if (status) status.textContent = translated('Clearing app data and restarting…');
    try {
      const bridge = api();
      if (!bridge?.clear_app_data_and_restart) throw new Error('Bridge not ready.');
      const result = await bridge.clear_app_data_and_restart();
      if (!result?.ok) {
        if (result?.error === 'badge_task_stopping') throw new Error('The badge task is still stopping. Try again in a moment.');
        throw new Error('Could not clear app data or restart.');
      }
      try { window.localStorage.clear(); window.sessionStorage.clear(); } catch (_) {}
      if (status) status.textContent = translated('Restarting…');
    } catch (error) {
      if (status) status.textContent = translated(error?.message || 'Could not clear app data or restart.');
      if (button) button.disabled = false;
    }
  }

  // ═════ [24-EVENT_BINDINGS] ═════════════════════════════════════
  // كل مستمعي الأحداث
  // ══════════════════════════════════════════════════════════════
  $('search').addEventListener('input', e => { state.query = e.target.value; state.page = 0; renderGames(); });
  $('load-more').addEventListener('click', () => { state.page++; renderGames(); });
  $('stop-all').addEventListener('click', () => { api()?.stop_all?.(); state.queue.forEach(x => x.running = false); renderQueue(); });
  $('account-button').onclick = () => { $('account-menu').hidden = !$('account-menu').hidden; };
  $('close-menu').onclick = () => { $('account-menu').hidden = true; };
  document.querySelectorAll('[data-account-action]').forEach(b => b.onclick = () => { action(b.dataset.accountAction); });
  $('close-settings').onclick = () => { $('settings-modal').hidden = true; };
  $('settings-modal').addEventListener('click', e => { if (e.target.id === 'settings-modal') $('settings-modal').hidden = true; });
  document.querySelectorAll('[data-theme]').forEach(b => b.onclick = () => applyTheme(b.dataset.theme));
  $('check-updates').onclick = checkUpdates;
  $('clear-cache-and-restart').onclick = requestClearAppDataConfirmation;
  $('confirm-clear-app-data').onclick = clearAppDataAndRestart;
  $('cancel-clear-app-data').onclick = () => closeClearAppDataConfirmation();
  $('clear-data-confirm-modal').addEventListener('click', e => {
    if (e.target.id === 'clear-data-confirm-modal') closeClearAppDataConfirmation();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !$('clear-data-confirm-modal').hidden) {
      e.preventDefault();
      closeClearAppDataConfirmation();
    }
  });
  document.querySelectorAll('.language-choice').forEach(button => button.onclick = () => {
    const lang = button.dataset.lang || 'en';
    applyLanguage(lang);
    api()?.save_language?.(lang);
  });
  $('close-support').onclick = () => { $('support-modal').hidden = true; };
  $('support-modal').addEventListener('click', e => { if (e.target.id === 'support-modal') $('support-modal').hidden = true; });
  $('join-support').onclick = () => api()?.open_support?.() || toast('Opening support server');
  $('badges-button').onclick = showBadges;
  $('close-badges').onclick = () => { $('badges-modal').hidden = true; };
  $('badges-modal').addEventListener('click', e => { if (e.target.id === 'badges-modal') $('badges-modal').hidden = true; });
  $('badges-login-btn').addEventListener('click', loginDiscordWeb);
  $('refresh-badges').addEventListener('click', () => scanAccountBadges(true));
  $('badges-action-btn').addEventListener('click', onBadgeActionClick);
  $('badge-confirm-back').addEventListener('click', cancelBadgeConfirmation);
  $('badge-confirm-submit').addEventListener('click', () => startBadgeCompletion(badgeConfirmationSelection));
  $('close-badge-error').onclick = closeBadgeErrorModal;
  $('badge-error-dismiss').onclick = closeBadgeErrorModal;
  $('copy-badge-error').onclick = copyBadgeErrorDetails;
  $('badge-error-modal').addEventListener('click', e => {
    if (e.target.id === 'badge-error-modal') closeBadgeErrorModal();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !$('badge-error-modal').hidden) closeBadgeErrorModal();
  });
  $('confirm-logout').onclick = () => { $('logout-modal').hidden = true; api()?.logout?.(); showScreen('login'); };
  $('cancel-logout').onclick = () => { $('logout-modal').hidden = true; };
  $('logout-modal').addEventListener('click', e => { if (e.target.id === 'logout-modal') $('logout-modal').hidden = true; });
  $('login-button').onclick = () => {
    const bridge = api();
    if (!bridge?.open_login) { toast('Bridge not ready.'); return; }
    cancelHealthChecks();
    membershipPollingActive = false;
    setLoginBusy(true);
    try { bridge.open_login(); }
    catch (e) { setLoginBusy(false); toast(e?.message || 'Login failed:'); }
  };
  $('join-button').onclick = () => beginMembershipPolling(true);
  $('back-to-login-button').onclick = () => {
    cancelHealthChecks();
    membershipPollingActive = false;
    state.hasSavedSession = false;
    showScreen('login');
    api()?.logout?.();
  };
  $('update-button').onclick = () => api()?.install_update?.() || toast('Starting update download');
  $('cancel-update').onclick = () => api()?.cancel_update?.() || toast('Cancelling update');
  $('window-minimize').onclick = () => api()?.minimize_window?.();
  $('window-maximize').onclick = () => api()?.toggle_maximize?.();
  $('window-close').onclick = () => api()?.close_window?.();

  // ═════ [25-GLOBAL_DRAG] ════════════════════════════════════════
  // السحب من أي مكان ميت
  // ══════════════════════════════════════════════════════════════
  let dragState = null;
  const NON_DRAG = 'button, input, select, textarea, a, label, [contenteditable="true"], .badge-tile, .game-card, .queue-item, .window-controls, .account-menu, .theme-choice, .modal-backdrop, progress, video, audio, iframe, [data-no-drag], .badge-nav-arrow';
  document.addEventListener('mousedown', e => {
    if (e.button !== 0) return;
    if (e.target.closest(NON_DRAG)) return;
    if (window.getSelection && window.getSelection().toString()) return;
    dragState = { x: e.screenX, y: e.screenY };
    e.preventDefault();
  });
  document.addEventListener('mousemove', e => {
    if (!dragState) return;
    const dx = e.screenX - dragState.x, dy = e.screenY - dragState.y;
    if (dx || dy) {
      api()?.move_window?.(dx, dy);
      dragState = { x: e.screenX, y: e.screenY };
    }
  });
  document.addEventListener('mouseup', () => { dragState = null; });

  // ═════ [26-EXPORT_INIT] ════════════════════════════════════════
  // window.sb3Web + استدعاءات البدء + pywebviewready
  // ══════════════════════════════════════════════════════════════
  window.sb3Web = {
    bootstrap, setGames,
    setQueue: q => { state.queue = q || []; renderQueue(); },
    notify: toast, showScreen, onBadgeLoginResult,
    setMembershipBusy, setLoginBusy, setHasSavedSession, setUserCount,
    clearAppDataAndRestart: requestClearAppDataConfirmation,
  };

  applyTheme(state.theme);
  applyLanguage(activeLocale);
  observeLocalization();
  showScreen('splash');
  renderGames();
  renderQueue();
  bindBadgeTiles();
  setupBadgeCarousels();

  setInterval(() => {
    if (state.badgeLoginActive) return;
    tickRunningTimers();
    healthTick();
  }, 1000);

  window.addEventListener('pywebviewready', async () => {
    try {
      const bridge = api();
      if (!bridge?.bootstrap) throw new Error('WebView bridge is unavailable');
      const data = await bridge.bootstrap();
      if (!data || typeof data !== 'object') throw new Error('WebView bootstrap returned no state');
      bootstrap(data);
      if (data.language && typeof applyLanguage === 'function') applyLanguage(data.language);
      bridge?.refresh_user_count?.();
      bootstrapReady = true;
      scheduleStartupRelease();
      bridge?.refresh_library?.();
      healthTick();
    } catch (e) {
      console.error('WebView startup failed:', e);
      bootstrapReady = true;
      pendingHealth = { status: 'login' };
      scheduleStartupRelease();
      const status = $('auth-status');
      if (status) status.textContent = translated('Could not initialize the app bridge. Check your connection and retry.');
      healthTick();
      toast('Web interface is running in safe preview mode');
    }
  });
})();
