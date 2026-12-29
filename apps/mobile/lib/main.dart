import 'dart:async';

import 'package:flutter/foundation.dart' show kIsWeb;

import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import 'api.dart';
import 'capture.dart';
part 'progress.dart';

void main() => runApp(const TraceApp());

class TraceApp extends StatefulWidget {
  const TraceApp({super.key});
  @override
  State<TraceApp> createState() => _TraceAppState();
}

class _TraceAppState extends State<TraceApp> {
  ThemeMode theme = ThemeMode.system;
  @override
  Widget build(BuildContext context) {
    ThemeData style(Brightness b) => ThemeData(
      useMaterial3: true,
      fontFamily: 'NotoSansTC',
      splashFactory: InkRipple.splashFactory,
      brightness: b,
      colorScheme: ColorScheme.fromSeed(
        seedColor: const Color(0xff006b58),
        brightness: b,
      ),
      inputDecorationTheme: const InputDecorationTheme(
        border: OutlineInputBorder(
          borderRadius: BorderRadius.all(Radius.circular(16)),
        ),
      ),
    );
    return MaterialApp(
      title: 'Trace.',
      debugShowCheckedModeBanner: false,
      theme: style(Brightness.light),
      darkTheme: style(Brightness.dark),
      themeMode: theme,
      home: Workspace(
        onTheme: (dark) =>
            setState(() => theme = dark ? ThemeMode.dark : ThemeMode.light),
      ),
    );
  }
}

class Workspace extends StatefulWidget {
  const Workspace({super.key, required this.onTheme});
  final ValueChanged<bool> onTheme;
  @override
  State<Workspace> createState() => _WorkspaceState();
}

class _WorkspaceState extends State<Workspace> {
  final api = TraceApi();
  int tab = 0;
  bool creativeMode = true;
  String activityKind = '';
  final email = TextEditingController();
  final password = TextEditingController();
  String query = '', filter = '';
  String? loginError;
  bool restoring = kIsWeb;
  @override
  void initState() {
    super.initState();
    if (kIsWeb) {
      restore();
    }
  }

  Future<void> restore() async {
    try {
      final data = await api.call('auth/restore', method: 'POST');
      if (data['access_token'] != null) {
        api.token = data['access_token'];
        await reload();
      } else if (data['expired'] == true) {
        loginError = '登入已到期，請重新登入';
      }
    } catch (e) {
      api.token = null;
      loginError = '無法還原登入，請確認服務或重新登入';
    } finally {
      if (mounted) {
        setState(() => restoring = false);
      }
    }
  }

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  bool busy = false, signup = false;
  Map<String, List<RowData>> rows = {};
  RowData profile = {}, insights = {};
  bool week = false;
  String projectFilter = '', tagFilter = '';
  bool timelineMode = false, timelineNewestFirst = true, timelineSelectMode = false;
  String timelineQuery = '', timelineType = '全部';
  DateTime? timelineFrom, timelineTo;
  final Set<String> timelineSelected = <String>{};
  String currentProjectId = '';
  String pdcaStageFilter = '全部';
  DateTimeRange? period;
  RowData? draft;
  List<RowData> list(String k) => rows[k] ?? [];
  DateTime day = DateTime.now();
  void message(String text) {
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
    }
  }

  Future<void> run(Future<void> Function() work) async {
    if (busy) return;
    setState(() => busy = true);
    try {
      await work();
    } catch (e) {
      message(
        e.toString().startsWith('Exception: ')
            ? e.toString().substring(11)
            : '無法連線，請確認服務已啟動',
      );
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
          if (api.token == null) {
            rows.clear();
            profile = {};
            insights = {};
            projectFilter = tagFilter = "";
            period = null;
            day = DateTime.now();
            draft = null;
            tab = 0;

            query = '';
            activityKind = '';
            filter = '';
          }
        });
      }
    }
  }

  Future<void> reload() async {
    final data = <String, List<RowData>>{};
    for (final k in [
      'projects',
      'records',
      'calendar',
      'enrollments',
      'goals',
      'opportunities',
    ]) {
      data[k] = (await api.call(k) as List).cast<RowData>();
    }
    profile = await api.call('profile');
    draft = await api.call('draft');
    insights = await api.call('insights');
    rows = data;
  }

  void login() => run(() async {
    loginError = null;
    if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(email.text.trim())) {
      loginError = '請輸入完整電子郵件地址';
      return;
    }
    if (password.text.runes.length < 10 || password.text.runes.length > 128) {
      loginError = '密碼長度須為 10 到 128 字元';
      return;
    }
    try {
      final data = await api.call(
        'auth/${signup ? 'register' : 'login'}',
        method: 'POST',
        body: {'email': email.text.trim(), 'password': password.text},
      );
      if (data['confirmation_required'] == true) {
        message('請先到信箱確認，再登入');
        return;
      }
      api.token = data['access_token'];
      password.clear();
      signup = false;
      await reload();
    } catch (e) {
      if (api.token != null) {
        rethrow;
      }
      loginError = e.toString().startsWith('Exception: ')
          ? e.toString().substring(11)
          : '無法連線，請檢查服務';
    }
  });
  Widget loginPage() => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(26),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 400),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Icon(Icons.route_rounded, size: 55),
                const SizedBox(height: 12),
                Text(
                  'Trace.',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.displayMedium?.copyWith(
                    fontWeight: FontWeight.w900,
                    letterSpacing: -2,
                  ),
                ),
                const Text('高中生 AI 學習歷程整合平台', textAlign: TextAlign.center),
                const SizedBox(height: 36),
                TextField(
                  key: const Key('email'),
                  keyboardType: TextInputType.emailAddress,
                  controller: email,
                  enabled: !busy,
                  autofillHints: const [AutofillHints.username],
                  decoration: const InputDecoration(labelText: '電子郵件'),
                ),
                const SizedBox(height: 14),
                TextField(
                  key: const Key('password'),
                  obscureText: true,
                  controller: password,
                  enabled: !busy,
                  autofillHints: [
                    signup ? AutofillHints.newPassword : AutofillHints.password,
                  ],
                  onSubmitted: (_) => login(),
                  decoration: const InputDecoration(labelText: '密碼（至少 10 字元）'),
                ),
                if (loginError != null)
                  Semantics(
                    liveRegion: true,
                    child: Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Text(
                        loginError!,
                        style: TextStyle(
                          color: Theme.of(context).colorScheme.error,
                        ),
                      ),
                    ),
                  ),
                const SizedBox(height: 24),
                FilledButton(
                  onPressed: busy ? null : login,
                  child: Text(signup ? '建立帳號' : '登入'),
                ),
                TextButton(
                  onPressed: busy
                      ? null
                      : () => setState(() {
                          signup = !signup;
                          loginError = null;
                        }),
                  child: Text(signup ? '已有帳號，返回登入' : '第一次使用？註冊帳號'),
                ),
                if (kIsWeb && !signup)
                  TextButton(
                    onPressed: () =>
                        launchUrl(Uri.base.resolve('/studio/reset.html')),
                    child: const Text('使用復原碼重設密碼'),
                  ),
                if (busy) const LinearProgressIndicator(),
              ],
            ),
          ),
        ),
      ),
    ),
  );
  String date(DateTime d) => d.toIso8601String().substring(0, 10);
  String local(String value) => date(DateTime.parse(value).toLocal());
  List<RowData> get upcoming =>
      list('opportunities')
          .where(
            (x) =>
                (x['deadline'] ?? '').toString().compareTo(
                  date(DateTime.now()),
                ) >=
                0,
          )
          .toList()
        ..sort((a, b) => a['deadline'].compareTo(b['deadline']));
  Future<void> edit(String kind, {RowData? old, String? newRecordType}) async {
    final names = {
      'records': '學習紀錄',
      'projects': '專案',
      'calendar': '日曆事件',
      'goals': '升學目標',
      'profile': '個人資料',
    };
    Map<String, String> fieldsFor(String type) => <String, String>{
      if (kind == 'goals') ...{
        'university': '目標大學',
        'department': '科系',
        'channel': '管道',
        'admission_year': '招生年度（西元）',
        'official_url': '招生簡章 HTTPS 連結（自行提供，未驗證）',
      } else if (kind == 'profile') ...{
        'display_name': '暱稱',
        'school': '學校',
        'grade': '年級',
        'interests': '興趣，以逗號分隔',
      } else
        'title': '標題',
      if (kind == 'projects') 'description': '說明',
      if (kind == 'records') ...{
        'raw_text': '原始紀錄',
        'motivation': '學習動機',
        'objective': '學習目標',
        'contribution': '個人分工',
        'learning': '學到什麼',
        'problem': '困難',
        'solution': '解決方法',
        'outcome': '成果',
        'reflection': '反思',
        'decision': '設計決策',
        'improvement': '改善方法',
        'verification': '驗證結果',
        'tags': '能力標籤，以逗號分隔',
      },
      if (kind == 'records' && type == 'image') ...{'ocr_text': 'OCR 辨識結果（可編輯）', 'caption': '圖片標註／說明'},
      if (kind == 'records' && type == 'audio') ...{'transcript': '語音逐字稿（可編輯）'},
      if (kind == 'records' && type == 'document') ...{'source_file': '文件來源及摘要'},
      if (kind == 'records' && type == 'inspiration') ...{'feasibility': '可行性評估', 'next_steps': '後續規劃'},
      if (kind == 'records' && type == 'practice') ...{'materials': '材料', 'tools': '工具', 'steps': '製作步驟', 'test_result': '測試結果'},
      if (kind == 'records' && type == 'debug') ...{'debug_status': '處理狀態', 'verification': '驗證結果'},
      if (kind == 'records' && type == 'experiment') ...{'variables': '實驗變因', 'data_table': '數據表格', 'conclusion': '實驗結論'},
      if (kind == 'records' && type == 'reflection') ...{'gains': '學習收穫', 'improvements': '未來改進'},
      if (kind == 'records' && type == 'achievement') ...{'event': '活動／競賽', 'award': '獎項或證書', 'role': '個人角色'},
      if (kind == 'records' && type == 'task') ...{'due_date': '截止日期', 'progress': '完成百分比', 'milestone': '里程碑'},
      if (kind == 'records' && type == 'reference') ...{'url': '網址', 'author': '作者／來源', 'summary': '文章摘要'},
    };
    final fresh = kind == 'records' && old == null;
    final doc = RowData.from(old ?? (fresh ? draft : null) ?? {})..remove('id');
    if (kind == 'records' && old == null && newRecordType != null) doc['record_type'] = newRecordType;
    var recordType = (doc['record_type'] ?? 'note').toString();
    var fields = fieldsFor(recordType);
    final at = kind == 'records' ? 'occurred_at' : 'starts_at';
    var when = doc[at] != null
        ? DateTime.parse(doc[at]).toLocal()
        : kind == 'calendar'
        ? day
        : DateTime.now();
    Timer? saveTimer;
    Future<void> pending = Future.value();
    void storeDraft() {
      if (!fresh) return;
      saveTimer?.cancel();
      saveTimer = Timer(const Duration(milliseconds: 650), () {
        final snapshot = RowData.from(doc)
          ..['occurred_at'] = when.toUtc().toIso8601String();
        if ((snapshot['title'] ?? '').toString().trim().isEmpty) {
          snapshot['title'] = '未命名草稿';
        }
        pending = pending.then((_) async {
          try {
            draft = await api.call('draft', method: 'PUT', body: snapshot);
          } catch (_) {
            message('草稿尚未保存，請檢查連線');
          }
        });
      });
    }

    final action = await showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (c) => StatefulBuilder(
        builder: (c, refresh) => SingleChildScrollView(
          padding: EdgeInsets.fromLTRB(
            20,
            0,
            20,
            MediaQuery.viewInsetsOf(c).bottom + 30,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(names[kind]!, style: Theme.of(c).textTheme.headlineSmall),
              if (fresh) const Text('新增紀錄時會自動暫存一份草稿。儲存後可從 ⋮ 加入附件。'),
              if (kind == 'records')
                DropdownButtonFormField<String>(
                  initialValue: recordType,
                  decoration: const InputDecoration(labelText: '紀錄類型（獨立操作介面）'),
                  isExpanded: true,
                  items: const [
                    DropdownMenuItem(value: 'image', child: Text('影像紀錄：照片、標註、OCR')),
                    DropdownMenuItem(value: 'audio', child: Text('語音紀錄：錄音、逐字稿')),
                    DropdownMenuItem(value: 'note', child: Text('學習筆記：文字與重點')),
                    DropdownMenuItem(value: 'document', child: Text('文件資料：PDF、Word、簡報')),
                    DropdownMenuItem(value: 'inspiration', child: Text('靈感紀錄：想法與規劃')),
                    DropdownMenuItem(value: 'practice', child: Text('實作紀錄：材料、工具、測試')),
                    DropdownMenuItem(value: 'debug', child: Text('問題與除錯：原因、驗證')),
                    DropdownMenuItem(value: 'experiment', child: Text('實驗紀錄：變因、數據、結論')),
                    DropdownMenuItem(value: 'reflection', child: Text('學習反思：心得與改進')),
                    DropdownMenuItem(value: 'achievement', child: Text('成果紀錄：作品、證書、貢獻')),
                    DropdownMenuItem(value: 'task', child: Text('任務與進度：期限、里程碑')),
                    DropdownMenuItem(value: 'reference', child: Text('參考資料：網址與摘要')),
                  ],
                  onChanged: (v) => refresh(() { recordType = v ?? 'note'; doc['record_type'] = recordType; fields = fieldsFor(recordType); }),
                ),
              if (kind == 'records')
                DropdownButtonFormField<String>(
                  initialValue: doc['pdca_stage'],
                  decoration: const InputDecoration(labelText: 'PDCA 階段（可選）'),
                  items: const [DropdownMenuItem(value: 'plan', child: Text('P 計畫：需求、方向與目標')), DropdownMenuItem(value: 'do', child: Text('D 執行：製作與實作')), DropdownMenuItem(value: 'check', child: Text('C 查核：測試與問題')), DropdownMenuItem(value: 'act', child: Text('A 改善：修正與下一輪'))],
                  onChanged: (v) => doc['pdca_stage'] = v,
                ),
              if (kind == 'records')
                DropdownButtonFormField<String>(
                  initialValue: doc['issue_id'],
                  decoration: const InputDecoration(labelText: '關聯原始問題（可選）'),
                  isExpanded: true,
                  items: [const DropdownMenuItem(value: null, child: Text('不關聯問題')), for (final issue in list('records').where((r) => (r['problem'] ?? '').toString().trim().isNotEmpty && r['id'] != old?['id'])) DropdownMenuItem(value: issue['id'], child: Text(issue['title']))],
                  onChanged: (v) => doc['issue_id'] = v,
                ),
              if (fresh && draft != null)
                TextButton(
                  onPressed: () => Navigator.pop(c, 'discard'),
                  child: const Text('捨棄暫存草稿'),
                ),
              if (['records', 'calendar'].contains(kind))
                ListTile(
                  leading: const Icon(Icons.event),
                  title: Text(
                    '${date(when)}  ${TimeOfDay.fromDateTime(when).format(c)}',
                  ),
                  onTap: () async {
                    final d = await showDatePicker(
                      context: c,
                      firstDate: DateTime(2000),
                      lastDate: DateTime(2100),
                      initialDate: when,
                    );
                    if (d == null || !c.mounted) return;
                    final t = await showTimePicker(
                      context: c,
                      initialTime: TimeOfDay.fromDateTime(when),
                    );
                    if (t != null && c.mounted) {
                      refresh(
                        () => when = DateTime(
                          d.year,
                          d.month,
                          d.day,
                          t.hour,
                          t.minute,
                        ),
                      );
                    }
                  },
                ),
              if (kind == 'records' || kind == 'calendar')
                DropdownButtonFormField<String>(
                  initialValue: doc['project_id'],
                  decoration: const InputDecoration(labelText: '所屬專案'),
                  isExpanded: true,
                  items: [
                    const DropdownMenuItem(value: null, child: Text('未指定')),
                    for (final p in list('projects'))
                      DropdownMenuItem<String>(
                        value: p['id'],
                        child: Text(p['title']),
                      ),
                  ],
                  onChanged: (v) => doc['project_id'] = v,
                ),
              if (kind == 'calendar')
                DropdownButtonFormField<String>(
                  initialValue: doc['kind'] ?? 'custom',
                  decoration: const InputDecoration(labelText: '事件種類'),
                  items: [
                    for (final e in {
                      'milestone': '專案里程碑',
                      'custom': '自訂事件',
                      'learning': '學習',
                      'deadline': '截止日',
                      'activity': '活動',
                    }.entries)
                      DropdownMenuItem(value: e.key, child: Text(e.value)),
                  ],
                  onChanged: (v) => doc['kind'] = v,
                ),
              if (kind == 'records' || kind == 'calendar')
                DropdownButtonFormField<int>(
                  initialValue: doc['opportunity_id'],
                  decoration: const InputDecoration(labelText: '關聯活動'),
                  isExpanded: true,
                  items: [
                    const DropdownMenuItem(value: null, child: Text('無')),
                    for (final o in list('opportunities').where(
                      (o) =>
                          o['id'] == doc['opportunity_id'] ||
                          list('enrollments')
                              .any((r) => r['opportunity_id'] == o['id']),
                    ))
                      DropdownMenuItem<int>(
                        value: o['id'],
                        child: Text(o['title']),
                      ),
                    if (doc['opportunity_id'] != null &&
                        !list('opportunities')
                            .any((o) => o['id'] == doc['opportunity_id']))
                      DropdownMenuItem<int>(
                        value: doc['opportunity_id'],
                        child: const Text('已封存活動'),
                      ),
                  ],
                  onChanged: (v) => doc['opportunity_id'] = v,
                ),
              for (final f in fields.entries)
                Padding(
                  padding: const EdgeInsets.only(top: 12),
                  child: TextFormField(
                    initialValue: ['tags', 'interests'].contains(f.key)
                        ? (doc[f.key] ?? []).join('，')
                        : doc[f.key]?.toString() ?? '',
                    decoration: InputDecoration(labelText: f.value),
                    minLines: f.key == 'raw_text' ? 3 : 1,
                    maxLines: 6,
                    onChanged: (v) {
                      doc[f.key] = ['tags', 'interests'].contains(f.key)
                          ? v
                                .split(RegExp('[，,]'))
                                .map((s) => s.trim())
                                .where((s) => s.isNotEmpty)
                                .toSet()
                                .toList()
                          : v;
                      storeDraft();
                    },
                  ),
                ),
              if (kind == 'records')
                SwitchListTile(
                  title: const Text('保留為草稿'),
                  value: doc['draft'] ?? true,
                  onChanged: (v) => refresh(() => doc['draft'] = v),
                ),
              if (kind == 'calendar' || kind == 'projects')
                DropdownButtonFormField<String>(
                  initialValue:
                      doc['status'] ??
                      (kind == 'calendar' ? 'planned' : 'active'),
                  items: const [
                    DropdownMenuItem(value: 'planned', child: Text('待參加')),
                    DropdownMenuItem(value: 'active', child: Text('進行中')),
                    DropdownMenuItem(value: 'done', child: Text('已完成')),
                  ],
                  onChanged: (v) => doc['status'] = v,
                ),
              const SizedBox(height: 18),
              FilledButton(
                onPressed: () => Navigator.pop(c, 'save'),
                child: const Text('儲存'),
              ),
              if (old != null && kind != 'profile')
                TextButton(
                  onPressed: () async {
                    final ok = await showDialog<bool>(
                      context: c,
                      builder: (d) => AlertDialog(
                        title: const Text('確定刪除？'),
                        content: const Text('相關證據也會移除。'),
                        actions: [
                          TextButton(
                            onPressed: () => Navigator.pop(d, false),
                            child: const Text('取消'),
                          ),
                          TextButton(
                            onPressed: () => Navigator.pop(d, true),
                            child: const Text('刪除'),
                          ),
                        ],
                      ),
                    );
                    if (ok == true && c.mounted) Navigator.pop(c, 'delete');
                  },
                  child: const Text('刪除'),
                ),
            ],
          ),
        ),
      ),
    );
    if (action == null && saveTimer?.isActive == true) {
      await Future<void>.delayed(const Duration(milliseconds: 700));
    }
    saveTimer?.cancel();
    await pending;
    if (action == 'discard') {
      await run(() async {
        await api.call('draft', method: 'DELETE');
        draft = null;
      });
      return;
    }
    if (action == null) return;
    if (kind == 'goals' && action != 'delete') {
      for (final k in ['official_url', 'admission_year']) {
        if ((doc[k] ?? '').toString().trim().isEmpty) {
          doc[k] = null;
        }
      }
    }
    if (kind == 'records' || kind == 'calendar') {
      doc[at] = when.toUtc().toIso8601String();
    }
    if (kind == 'records') doc['record_type'] = recordType;
    if (kind == 'records' && action != 'delete' &&
        (doc['raw_text'] ?? '').toString().trim().isEmpty &&
        ['learning', 'problem', 'solution', 'outcome', 'reflection', 'motivation', 'objective', 'contribution']
            .every((k) => (doc[k] ?? '').toString().trim().isEmpty)) {
      message('請輸入文字內容或使用拍照、錄音、文件新增紀錄');
      return;
    }
    await run(() async {
      final path = kind == 'profile' || old == null
          ? kind
          : '$kind/${old['id']}';
      await api.call(
        path,
        method: action == 'delete'
            ? 'DELETE'
            : old == null
            ? 'POST'
            : 'PUT',
        body: action == 'delete' ? null : doc,
      );
      if (fresh) {
        await api.call('draft', method: 'DELETE');
        draft = null;
      }
      await reload();
    });
  }

  Widget section(String title, {VoidCallback? add}) => Padding(
    padding: const EdgeInsets.only(top: 18, bottom: 8),
    child: Row(
      children: [
        Expanded(
          child: Text(
            title,
            style: Theme.of(context).textTheme.titleLarge
                ?.copyWith(fontWeight: FontWeight.bold),
          ),
        ),
        if (add != null)
          IconButton(
            tooltip: '新增$title',
            onPressed: add,
            icon: const Icon(Icons.add_circle_outline),
          ),
      ],
    ),
  );
  Widget entry(String kind, RowData row) => Card(
    elevation: 0,
    child: ListTile(
      title: Text(kind == 'records' ? '${recordTypeName(row['record_type'])}｜${row['title']}' : (row['title'] ?? row['university'])),
      subtitle: Text(
        switch (kind) {
          'records' =>
            '${local(row['occurred_at'])} · ${row['draft'] ? '草稿' : '已整理'}\n${row['raw_text']}',
          'calendar' => '${local(row['starts_at'])} · ${status(row['status'])}',
          'projects' => status(row['status']),
          _ => row['department'] ?? '',
        },
        maxLines: 3,
        overflow: TextOverflow.ellipsis,
      ),
      trailing: kind == 'records'
          ? PopupMenuButton<String>(
              onSelected: (choice) => recordAction(row, choice),
              itemBuilder: (_) => const [
                PopupMenuItem(value: 'camera', child: Text('拍照留證')),
                PopupMenuItem(value: 'voice', child: Text('錄音並轉文字')),
                PopupMenuItem(value: 'transcribe', child: Text('轉錄已存 WAV')),
                PopupMenuItem(value: 'organize', child: Text('整理原文與能力標籤')),
                PopupMenuItem(value: 'attach', child: Text('上傳照片、文件或 WAV')),
                PopupMenuItem(value: 'files', child: Text('查看附件')),
                PopupMenuItem(value: 'pdf', child: Text('匯出 PDF')),
                PopupMenuItem(value: 'docx', child: Text('匯出 Word')),
              ],
            )
          : const Icon(Icons.chevron_right),
      onTap: () => edit(kind, old: row),
    ),
  );
  String recordTypeName(dynamic t) => const {
    'image':'影像', 'audio':'語音', 'note':'筆記', 'document':'文件',
    'inspiration':'靈感', 'practice':'實作', 'debug':'除錯', 'experiment':'實驗',
    'reflection':'反思', 'achievement':'成果', 'task':'任務', 'reference':'參考',
  }[t] ?? '筆記';
  String status(String? s) =>
      {'planned': '待參加', 'active': '進行中', 'done': '已完成'}[s] ?? '';
  Widget opportunity(RowData o) {
    final saved = list('enrollments')
        .where((r) => r['opportunity_id'] == o['id'])
        .firstOrNull;
    return Card(
      elevation: 0,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(o['title'], style: Theme.of(context).textTheme.titleMedium),
            Text('${o['level'] ?? '學制待確認'} · ${o['deadline'] ?? '截止日未知'}'),
            if ((o['summary'] ?? '').isNotEmpty)
              Text(o['summary'], maxLines: 3, overflow: TextOverflow.ellipsis),
            Wrap(
              children: [
                TextButton(
                  onPressed: () async {
                    final u = Uri.tryParse(o['url'] ?? '');
                    if (u != null && ['https', 'http'].contains(u.scheme)) {
                      await launchUrl(u);
                    }
                  },
                  child: const Text('官方公告'),
                ),
                IconButton(
                  tooltip: '收藏',
                  icon: Icon(
                    saved == null ? Icons.bookmark_border : Icons.bookmark,
                  ),
                  onPressed: () => run(() async {
                    if (saved != null) {
                      await api.call(
                        'enrollments/${saved['id']}',
                        method: 'DELETE',
                      );
                    } else {
                      await api.call(
                        'enrollments',
                        method: 'POST',
                        body: {'opportunity_id': o['id']},
                      );
                    }
                    await reload();
                  }),
                ),
                if (saved != null)
                  DropdownButton<String>(
                    value: saved['status'],
                    items:
                        const {
                              'saved': '已收藏',
                              'preparing': '準備中',
                              'registered': '已報名',
                              'done': '已完成',
                            }.entries
                            .map(
                              (e) => DropdownMenuItem(
                                value: e.key,
                                child: Text(e.value),
                              ),
                            )
                            .toList(),
                    onChanged: (v) => run(() async {
                      await api.call(
                        'enrollments/${saved['id']}',
                        method: 'PUT',
                        body: {'opportunity_id': o['id'], 'status': v},
                      );
                      await reload();
                    }),
                  ),
                if (o['deadline'] != null &&
                    !list('calendar')
                        .any((e) => e['opportunity_id'] == o['id']))
                  IconButton(
                    tooltip: '加入個人日曆',
                    icon: const Icon(Icons.event_available),
                    onPressed: () => run(() async {
                      await api.call(
                        'calendar',
                        method: 'POST',
                        body: {
                          'title': '截止｜${o['title']}',
                          'starts_at': "${o['deadline']}T00:00:00+08:00",
                          'kind': 'deadline',
                          'opportunity_id': o['id'],
                        },
                      );
                      await reload();
                      message('已加入個人日曆，實際截止時間請看公告');
                    }),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  void recordAction(RowData row, String choice) => run(() async {
    final id = row['id'];
    if (choice == 'camera' || choice == 'voice') {
      final audio = await capture(context, api, id, choice);
      if (audio != null && mounted) {
        message('已儲存附件');
        if (choice == 'voice' && await reviewJob(context, api, row, audio)) {
          await reload();
        }
      }
      return;
    }
    if (choice == 'organize') {
      if (await reviewJob(context, api, row, null)) {
        await reload();
      }
      return;
    }
    if (choice == 'attach') {
      await api.attach(id);
      await reload();
      return;
    }
    final assets = (await api.call('records/$id/evidence') as List)
        .cast<RowData>();
    if (!mounted) return;
    if (choice == 'transcribe') {
      final wav = assets.where((f) => f['mime'] == 'audio/wav').toList();
      if (wav.isEmpty) {
        message('請先儲存 WAV 錄音');
        return;
      }
      final selected = await showDialog<String>(
        context: context,
        builder: (c) => SimpleDialog(
          title: const Text('選擇錄音'),
          children: [
            for (final (i, f) in wav.indexed)
              SimpleDialogOption(
                onPressed: () => Navigator.pop(c, f['id']),
                child: Text("錄音 ${i + 1} · ${f['size']} bytes"),
              ),
          ],
        ),
      );
      if (selected != null &&
          mounted &&
          await reviewJob(context, api, row, selected)) {
        await reload();
      }
      return;
    }
    if (choice == 'files') {
      if (assets.isEmpty) {
        message('本紀錄尚無附件');
        return;
      }
      final file = await showDialog<RowData>(
        context: context,
        builder: (c) => SimpleDialog(
          title: const Text('下載附件'),
          children: [
            for (final f in assets)
              SimpleDialogOption(
                onPressed: () => Navigator.pop(c, f),
                child: Text("${f['mime']} · ${f['size']} bytes"),
              ),
          ],
        ),
      );
      if (file != null) {
        final ext =
            {
              'image/jpeg': 'jpg',
              'audio/wav': 'wav',
              'application/pdf': 'pdf',
              'text/plain': 'txt',
            }[file['mime']] ??
            'docx';
        await api.download("evidence/${file['id']}", 'trace.$ext');
      }
      return;
    }
    final selected = <String>{};
    final photos = assets.where((x) => x['mime'] == 'image/jpeg').toList();
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => StatefulBuilder(
        builder: (c, refresh) => AlertDialog(
          title: Text('匯出 ${choice.toUpperCase()}'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(row['title']),
                for (final (i, file) in photos.indexed)
                  CheckboxListTile(
                    title: Text('照片 ${i + 1}'),
                    value: selected.contains(file['id']),
                    onChanged: (value) => refresh(() {
                      if (value == true) {
                        selected.add(file['id']);
                      } else {
                        selected.remove(file['id']);
                      }
                    }),
                  ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: const Text('取消'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(c, true),
              child: const Text('確認匯出'),
            ),
          ],
        ),
      ),
    );
    if (ok == true) {
      await api.download(
        'exports',
        'trace.$choice',
        body: {
          'format': choice,
          'records': [id],
          'title': row['title'],
          'photos': selected.toList(),
        },
      );
    }
  });

  Future<void> quickRecord(String action) async {
    await run(() async {
      if (action == 'text') { await edit('records'); return; }
      final images = (action == 'camera' || action == 'gallery') ? await imageTool(context, camera: action == 'camera') : null;
      final input = images == null ? await collectInput(context, action == 'attach' ? 'file' : action) : images.firstOrNull;
      if (input == null) return;
      final created = await api.call('records', method: 'POST', body: {
        'title': input.kind == 'audio' ? '手機語音紀錄' : input.kind == 'image' ? '手機照片紀錄' : '手機文件紀錄',
        'record_type': input.kind == 'audio' ? 'audio' : input.kind == 'image' ? 'image' : 'document',
        'raw_text': '', 'occurred_at': DateTime.now().toUtc().toIso8601String(), 'draft': false,
        if (currentProjectId.isNotEmpty) 'project_id': currentProjectId,
      }) as RowData;
      for (final image in images ?? [input]) await api.upload(created['id'], image.bytes, image.filename);
      await reload();
      message('已取得內容並儲存原始附件');
    });
  }
  Future<void> syncGoogle() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('同步到 Google Calendar？'),
        content: Text(
          '將 ${list("calendar").length} 筆個人日曆事件的標題和日期送至 Google 的 Trace. 專用日曆。僅新增或更新，不刪除。請使用自己的 Google 帳號。',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c),
            child: const Text('取消'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(c, true),
            child: const Text('繼續授權'),
          ),
        ],
      ),
    );
    if (ok == true) {
      await run(() async {
        final link = await api.call('google/start', method: 'POST');
        await launchUrl(Uri.parse(link['url']), webOnlyWindowName: '_self');
      });
    }
  }

  Future<void> exportTimeline() async {
    String title = '我的學習歷程', project = '', style = 'academic';
    DateTimeRange? dates;
    final selected = <String>{};
    final format = await showDialog<String>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (c, refresh) {
          final visible = list('records').where((r) {
            final d = DateUtils.dateOnly(
              DateTime.parse(r['occurred_at']).toLocal(),
            );
            return (project.isEmpty || r['project_id'] == project) &&
                (dates == null ||
                    (!d.isBefore(dates!.start) && !d.isAfter(dates!.end)));
          }).toList();
          return AlertDialog(
            title: const Text('時間軸報告'),
            content: SizedBox(
              width: 500,
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    TextFormField(
                      initialValue: title,
                      decoration: const InputDecoration(labelText: '報告標題'),
                      maxLength: 160,
                      onChanged: (v) => refresh(() => title = v),
                    ),
                    DropdownButtonFormField<String>(
                      initialValue: project,
                      isExpanded: true,
                      decoration: const InputDecoration(labelText: '專案'),
                      items: [
                        const DropdownMenuItem(value: '', child: Text('全部專案')),
                        for (final p in list('projects'))
                          DropdownMenuItem<String>(
                            value: p['id'],
                            child: Text(p['title']),
                          ),
                      ],
                      onChanged: (v) => refresh(() {
                        project = v ?? '';
                        selected.clear();
                      }),
                    ),
                    DropdownButtonFormField<String>(
                      initialValue: style,
                      decoration: const InputDecoration(labelText: 'PDF 版型'),
                      items: [
                        for (final e in {
                          'academic': '學術',
                          'tech': '科技',
                          'creative': '創意',
                        }.entries)
                          DropdownMenuItem(value: e.key, child: Text(e.value)),
                      ],
                      onChanged: (v) => style = v!,
                    ),
                    TextButton(
                      onPressed: () async {
                        final d = await showDateRangePicker(
                          context: c,
                          firstDate: DateTime(2000),
                          lastDate: DateTime(2100),
                          initialDateRange: dates,
                        );
                        if (d != null && c.mounted) {
                          refresh(() {
                            dates = d;
                            selected.clear();
                          });
                        }
                      },
                      child: Text(
                        dates == null
                            ? '篩選日期'
                            : '${date(dates!.start)} 至 ${date(dates!.end)}',
                      ),
                    ),
                    if (dates != null)
                      TextButton(
                        onPressed: () => refresh(() {
                          dates = null;
                          selected.clear();
                        }),
                        child: const Text('清除日期'),
                      ),
                    if (selected.isNotEmpty)
                      ExpansionTile(
                        title: const Text('預覽報告內容'),
                        children: [
                          Text(title),
                          for (final row in visible.reversed.where(
                            (r) => selected.contains(r['id']),
                          ))
                            ListTile(
                              title: Text(row['title']),
                              subtitle: Text(
                                [
                                  for (final k in [
                                    'raw_text',
                                    'motivation',
                                    'objective',
                                    'contribution',
                                    'learning',
                                    'problem',
                                    'solution',
                                    'outcome',
                                    'reflection',
                                  ])
                                    if ((row[k] ?? '').isNotEmpty) row[k],
                                  row['tags'].join('、'),
                                ].join('\n'),
                              ),
                              trailing: const Icon(Icons.edit),
                              onTap: () {
                                Navigator.pop(c);
                                edit('records', old: row);
                              },
                            ),
                        ],
                      ),
                    Text('已選 ${selected.length} / 50 筆，僅含文字。照片請從單筆紀錄匯出。'),
                    for (final r in visible)
                      CheckboxListTile(
                        title: Text(r['title']),
                        subtitle: Text(
                          "${local(r['occurred_at'])} · ${r['draft'] ? '草稿' : '已整理'}",
                        ),
                        value: selected.contains(r['id']),
                        onChanged: (v) => refresh(() {
                          if (v == false) {
                            selected.remove(r['id']);
                          } else if (selected.length < 50) {
                            selected.add(r['id']);
                          }
                        }),
                      ),
                  ],
                ),
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(c),
                child: const Text('取消'),
              ),
              for (final f in ['pdf', 'docx'])
                FilledButton(
                  onPressed: selected.isEmpty || title.trim().isEmpty
                      ? null
                      : () => Navigator.pop(c, f),
                  child: Text(f.toUpperCase()),
                ),
            ],
          );
        },
      ),
    );
    if (format != null) {
      await api.download(
        'exports',
        'trace.$format',
        body: {
          'format': format,
          'style': style,
          'records': selected.toList(),
          'title': title,
        },
      );
    }
  }

  List<RowData> timelineRows([String? projectId]) {
    final q = timelineQuery.trim().toLowerCase();
    final out = list('records').where((r) {
      if ((r['draft'] ?? false) == true) return false;
      if (projectId != null && r['project_id'] != projectId) return false;
      final at = DateTime.tryParse('${r['occurred_at']}')?.toLocal();
      if (at == null) return false;
      if (timelineFrom != null && at.isBefore(timelineFrom!)) return false;
      if (timelineTo != null && at.isAfter(timelineTo!.add(const Duration(days: 1)))) return false;
      final text = '${r['title']} ${r['raw_text']} ${r['problem']} ${r['solution']} ${r['reflection']}'.toLowerCase();
      if (q.isNotEmpty && !text.contains(q)) return false;
      if (timelineType == '照片' && !(r['raw_text'] ?? '').toString().contains('[照片]')) return false;
      if (timelineType == '錄音' && !(r['raw_text'] ?? '').toString().contains('[錄音]')) return false;
      if (timelineType == '文件' && !(r['raw_text'] ?? '').toString().contains('[文件]')) return false;
      return true;
    }).toList();
    out.sort((a,b) => '${a['occurred_at']}'.compareTo('${b['occurred_at']}') * (timelineNewestFirst ? -1 : 1));
    return out;
  }

  Widget timelineCard(RowData r) {
    final at = DateTime.tryParse('${r['occurred_at']}')?.toLocal();
    final title = (r['title'] ?? '未命名紀錄').toString();
    final summary = (r['raw_text'] ?? '').toString().trim();
    final selected = timelineSelected.contains(r['id']);
    return Card(child: InkWell(onTap: () { if (timelineSelectMode) { setState(() => selected ? timelineSelected.remove(r['id']) : timelineSelected.add(r['id'])); } else { edit('records', old: r); } }, child: Padding(padding: const EdgeInsets.all(14), child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Column(children: [Icon(selected ? Icons.check_circle : Icons.radio_button_unchecked, color: selected ? Theme.of(context).colorScheme.primary : null), const SizedBox(height: 4), Icon(Icons.timeline, color: Theme.of(context).colorScheme.primary)]),
      const SizedBox(width: 12), Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(at == null ? '日期待補' : '${date(at)} ${TimeOfDay.fromDateTime(at).format(context)}', style: Theme.of(context).textTheme.labelMedium), Text(title, style: Theme.of(context).textTheme.titleMedium), if ((r['project_id'] ?? '').toString().isNotEmpty) Text('已關聯專題', style: Theme.of(context).textTheme.labelSmall), if (summary.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 6), child: Text(summary, maxLines: 3, overflow: TextOverflow.ellipsis)), for (final pair in {'遇到問題': r['problem'], '解決方法': r['solution'], '個人貢獻': r['contribution'], '學習反思': r['reflection']}.entries) if ((pair.value ?? '').toString().trim().isNotEmpty) Text('${pair.key}：${pair.value}', maxLines: 2, overflow: TextOverflow.ellipsis)]))
    ]))));
  }

  List<Widget> learningTimeline([String? projectId]) {
    final records = timelineRows(projectId);
    final projects = list('projects');
    final months = <String, List<RowData>>{};
    for (final r in records) { final at = DateTime.tryParse('${r['occurred_at']}')?.toLocal(); final key = at == null ? '日期待補' : '${at.year} 年 ${at.month} 月'; (months[key] ??= []).add(r); }
    return [
      Wrap(spacing: 8, runSpacing: 8, children: [FilterChip(label: const Text('列表'), selected: !timelineMode, onSelected: (_) => setState(() => timelineMode = false)), FilterChip(label: const Text('回顧時間軸'), selected: timelineMode, onSelected: (_) => setState(() => timelineMode = true)), FilterChip(label: Text(timelineNewestFirst ? '最新到最舊' : '最舊到最新'), selected: false, onSelected: (_) => setState(() => timelineNewestFirst = !timelineNewestFirst)), FilterChip(label: Text(timelineSelectMode ? '完成多選' : '多選素材'), selected: timelineSelectMode, onSelected: (_) => setState(() => timelineSelectMode = !timelineSelectMode))]),
      if (timelineMode) ...[
        TextField(decoration: const InputDecoration(prefixIcon: Icon(Icons.search), labelText: '搜尋紀錄'), onChanged: (v) => setState(() => timelineQuery = v)),
        DropdownButtonFormField<String>(initialValue: timelineType, decoration: const InputDecoration(labelText: '資料類型'), items: const [DropdownMenuItem(value: '全部', child: Text('全部')), DropdownMenuItem(value: '照片', child: Text('照片')), DropdownMenuItem(value: '錄音', child: Text('錄音')), DropdownMenuItem(value: '文字', child: Text('文字')), DropdownMenuItem(value: '文件', child: Text('文件'))], onChanged: (v) => setState(() => timelineType = v ?? '全部')),
        if (timelineSelectMode && timelineSelected.isNotEmpty) Card(child: ListTile(title: Text('已選取 ${timelineSelected.length} 筆紀錄'), subtitle: Text('可至學習歷程製作中心選取相同來源素材'), trailing: FilledButton(onPressed: () => launchUrl(Uri.base.resolve('/studio/')), child: const Text('加入製作中心')))),
        Text('共 ${records.length} 筆｜未補充反思 ${records.where((r) => (r['reflection'] ?? '').toString().trim().isEmpty).length} 筆'),
        for (final e in months.entries) ...[Padding(padding: const EdgeInsets.only(top: 14, bottom: 5), child: Text(e.key, style: Theme.of(context).textTheme.titleMedium)), for (final r in e.value) timelineCard(r)]
      ] else ...[for (final r in records) entry('records', r)],
      if (records.isEmpty) const Padding(padding: EdgeInsets.all(20), child: Text('目前沒有符合條件的正式學習紀錄')),
      if (projectId == null) ...[const Divider(), Text('回顧統計', style: TextStyle(fontWeight: FontWeight.bold)), Text('月份紀錄：${months.entries.map((e) => '${e.key} ${e.value.length}筆').join('、')}'), Text('專題紀錄：${projects.map((p) => '${p['title']} ${records.where((r) => r['project_id'] == p['id']).length}筆').join('、')}')]
    ];
  }

  Widget projectPdcaView(String projectId) {
    final rows = timelineRows(projectId).where((r) => pdcaStageFilter == '全部' || r['pdca_stage'] == pdcaStageFilter).toList();
    final stageName = {'plan':'P 計畫','do':'D 執行','check':'C 查核','act':'A 改善'};
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const Divider(),
      const Text('PDCA 回顧（可多輪循環）', style: TextStyle(fontWeight: FontWeight.bold)),
      DropdownButton<String>(value: pdcaStageFilter, items: const [DropdownMenuItem(value:'全部',child:Text('全部階段')),DropdownMenuItem(value:'plan',child:Text('P 計畫')),DropdownMenuItem(value:'do',child:Text('D 執行')),DropdownMenuItem(value:'check',child:Text('C 查核')),DropdownMenuItem(value:'act',child:Text('A 改善'))], onChanged: (v)=>setState(()=>pdcaStageFilter=v??'全部')),
      for (final r in rows) Card(child: ListTile(
        leading: CircleAvatar(child: Text(stageName[r['pdca_stage']]?.substring(0,1) ?? '·')),
        title: Text('${stageName[r['pdca_stage']] ?? '未分類'}｜${r['title']}'),
        subtitle: Text([
          if ((r['problem'] ?? '').toString().trim().isNotEmpty) '問題：${r['problem']}',
          if ((r['decision'] ?? '').toString().trim().isNotEmpty) '決策：${r['decision']}',
          if ((r['improvement'] ?? '').toString().trim().isNotEmpty) '改善：${r['improvement']}',
          if ((r['verification'] ?? '').toString().trim().isNotEmpty) '驗證：${r['verification']}',
          if ((r['problem'] ?? '').toString().trim().isNotEmpty && (r['verification'] ?? '').toString().trim().isEmpty) '狀態：待驗證',
        ].join('\n')),
        onTap: ()=>edit('records', old:r),
      )),
      if (rows.isEmpty) const Text('此階段尚無正式紀錄'),
    ]);
  }

  List<Widget> creativeContent() {
    final rec = list('records'), projects = list('projects');
    final incomplete = rec.where((r) {
      final v = (r['reflection'] ?? r['learning'] ?? '').toString().trim();
      return v.isEmpty || v == '反思';
    }).toList();
    switch (tab) {
      case 0:
        return [
          Container(
            padding: const EdgeInsets.all(22),
            decoration: BoxDecoration(
              color: Theme.of(context).colorScheme.primaryContainer,
              borderRadius: BorderRadius.circular(26),
            ),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(date(DateTime.now())),
              const SizedBox(height: 8),
              Text('今天，留下什麼收穫？',
                  style: Theme.of(context).textTheme.headlineSmall),
              Text('${rec.length} 筆紀錄　${projects.length} 個專題'),
              const SizedBox(height: 8),
              DropdownButtonFormField<String>(
                initialValue: currentProjectId.isEmpty ? null : currentProjectId,
                decoration: const InputDecoration(labelText: '目前專案（可選）'),
                items: [const DropdownMenuItem(value: '', child: Text('不指定專案')), for (final p in projects) DropdownMenuItem(value: p['id'], child: Text(p['title']))],
                onChanged: (v) => setState(() => currentProjectId = v ?? ''),
              ),
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: busy ? null : () => edit('records'),
                icon: const Icon(Icons.add_a_photo_outlined),
                label: const Text('快速紀錄'),
              ),
              const SizedBox(height: 10),
              Wrap(spacing: 8, runSpacing: 8, children: [
                OutlinedButton.icon(onPressed: busy ? null : () => quickRecord('camera'), icon: const Icon(Icons.camera_alt), label: const Text('拍照')),
                OutlinedButton.icon(onPressed: busy ? null : () => quickRecord('gallery'), icon: const Icon(Icons.photo_library), label: const Text('相簿')),
                OutlinedButton.icon(onPressed: busy ? null : () => quickRecord('attach'), icon: const Icon(Icons.description), label: const Text('文件')),
                OutlinedButton.icon(onPressed: busy ? null : () => quickRecord('voice'), icon: const Icon(Icons.mic), label: const Text('錄音')),
                OutlinedButton.icon(onPressed: busy ? null : () => quickRecord('text'), icon: const Icon(Icons.edit_note), label: const Text('文字')),
              ]),
              const SizedBox(height: 14),
              const Text('新增其他紀錄類型', style: TextStyle(fontWeight: FontWeight.bold)),
              Wrap(spacing: 6, children: [
                for (final e in const {'inspiration':'靈感','practice':'實作','debug':'除錯','experiment':'實驗','reflection':'反思','achievement':'成果','task':'任務','reference':'參考'}.entries)
                  ActionChip(label: Text(e.value), onPressed: () => edit('records', newRecordType: e.key)),
              ]),
            ]),
          ),
          section('近期學習紀錄'),
          for (final r in rec.take(4)) entry('records', r),
          TextButton.icon(onPressed: () => setState(() { tab = 1; timelineMode = true; }), icon: const Icon(Icons.timeline), label: const Text('查看完整學習時間軸')),
          section('進行中的學習專題', add: () => edit('projects')),
          for (final x in projects.where((p) => p['status'] == 'active').take(3))
            entry('projects', x),
          section('待補充的學習反思'),
          if (incomplete.isEmpty) const Text('目前沒有待補充項目'),
          for (final r in incomplete.take(3))
            ListTile(
              leading: const Icon(Icons.question_answer_outlined),
              title: Text((r['title'] ?? '未命名紀錄').toString()),
              subtitle: const Text('請補充做了什麼、遇到什麼問題及自己的工作'),
              onTap: () => edit('records', old: r),
            ),
          section('學習歷程草稿'),
          ListTile(
            leading: const Icon(Icons.edit_document),
            title: Text(draft == null ? '尚未建立草稿' : '繼續編輯學習歷程'),
            subtitle: const Text('選取紀錄後可進入製作中心'),
            onTap: () => launchUrl(Uri.base.resolve('/studio/')),
          ),
        ];
      case 1:
        return [
          section('學習紀錄', add: () => edit('records')),
          Wrap(spacing: 8, runSpacing: 8, children: [
            FilledButton.icon(onPressed: busy ? null : () => quickRecord('camera'), icon: const Icon(Icons.camera_alt), label: const Text('拍照')),
            FilledButton.icon(onPressed: busy ? null : () => quickRecord('gallery'), icon: const Icon(Icons.photo_library), label: const Text('相簿')),
            FilledButton.icon(onPressed: busy ? null : () => quickRecord('attach'), icon: const Icon(Icons.description), label: const Text('文件')),
            FilledButton.icon(onPressed: busy ? null : () => quickRecord('voice'), icon: const Icon(Icons.mic), label: const Text('錄音')),
            FilledButton.icon(onPressed: busy ? null : () => quickRecord('text'), icon: const Icon(Icons.text_fields), label: const Text('文字')),
          ]),
          const Text('照片、錄音、文字與文件會保留在原始紀錄中。'),
          ...learningTimeline(),
        ];
      case 2:
        return [
          section('學習專題', add: () => edit('projects')),
          for (final x in projects)
            ExpansionTile(
              title: Text((x['title'] ?? '未命名專題').toString()),
              subtitle: Text((x['description'] ?? '可從紀錄頁建立關聯').toString()),
              children: [
                Builder(builder: (_) {
                  final pr = rec.where((r) => r['project_id'] == x['id']).toList();
                  final unresolved = pr.where((r) => (r['problem'] ?? '').toString().trim().isNotEmpty && (r['verification'] ?? '').toString().trim().isEmpty).length;
                  final stages = {for (final s in ['plan','do','check','act']) s: pr.where((r) => r['pdca_stage'] == s).length};
                  return Padding(padding: const EdgeInsets.all(12), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text('專案進度：${pr.length} 筆紀錄 · 未解決問題 $unresolved 件'), Text('PDCA 多輪：P ${stages['plan']}／D ${stages['do']}／C ${stages['check']}／A ${stages['act']}'), if (unresolved > 0) const Text('請在紀錄中補充改善方法與驗證結果。') ]));
                }),
                projectPdcaView(x['id']),
                ...learningTimeline(x['id']),
              ],
            ),
          section('學習時間軸'),
          ...learningTimeline(),
        ];
      case 3:
        return [
          section('學習歷程製作'),
          const Text('選取多筆紀錄、圖片與附件後，可在製作中心編輯章節、核對來源並匯出文件。'),
          FilledButton.icon(
            onPressed: () => launchUrl(Uri.base.resolve('/studio/')),
            icon: const Icon(Icons.open_in_new),
            label: const Text('開啟學習歷程製作中心'),
          ),
          section('固定問題引導'),
          for (final q in const [
            '我這次實際做了什麼？',
            '我使用了哪些工具或方法？',
            '遇到什麼問題？我是如何處理的？',
            '哪些工作是我自己負責的？',
            '這次學到了什麼？下一步想改進什麼？',
          ]) ListTile(leading: const Icon(Icons.help_outline), title: Text(q)),
          section('來源追溯'),
          const Text('製作中心中的段落與圖片都應回到原始紀錄核對，未確認內容請保留待補。'),
        ];
      default:
        return [
          ListTile(
            leading: const Icon(Icons.person_outline),
            title: Text((profile['display_name'] ?? '個人設定').toString()),
            subtitle: Text('${profile['school'] ?? ''} ${profile['grade'] ?? ''}'),
            onTap: () => edit('profile', old: profile),
          ),
          SwitchListTile(
            title: const Text('深色模式'),
            value: Theme.of(context).brightness == Brightness.dark,
            onChanged: widget.onTheme,
          ),
          ListTile(
            leading: const Icon(Icons.more_horiz),
            title: const Text('其他功能：日曆、探索與升學分析'),
            subtitle: const Text('保留原功能，切換回完整工作區'),
            onTap: () => setState(() => creativeMode = false),
          ),
          if (kIsWeb)
            ListTile(
              leading: const Icon(Icons.timer_outlined),
              title: const Text('研究測試工具'),
              subtitle: const Text('記錄時間、欄位完整度、步驟與證據查閱結果'),
              onTap: () => launchUrl(Uri.base.resolve('/research.html')),
            ),
        ];
    }
  }

  List<Widget> content() {
    if (creativeMode) return creativeContent();
    final rec = list('records'),
        projects = list('projects'),
        events = list('calendar');
    final today = events.where(
      (r) => local(r['starts_at']) == date(DateTime.now()),
    );
    switch (tab) {
      case 0:
        return [
          Container(
            padding: const EdgeInsets.all(22),
            decoration: BoxDecoration(
              color: Theme.of(context).colorScheme.primaryContainer,
              borderRadius: BorderRadius.circular(26),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(date(DateTime.now())),
                const SizedBox(height: 10),
                Text(
                  '今天，留下什麼收穫？',
                  style: Theme.of(context).textTheme.headlineSmall
                      ?.copyWith(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 14),
                Text(
                  '${rec.length} 筆紀錄   ·   ${projects.length} 個專案   ·   ${today.length} 項日程',
                ),
                const SizedBox(height: 14),
                FilledButton.icon(
                  onPressed: () => edit('records'),
                  icon: const Icon(Icons.edit_note),
                  label: const Text('快速紀錄'),
                ),
              ],
            ),
          ),
          section('今日任務', add: () => edit('calendar')),
          if (today.isEmpty) const Text('今天還沒有安排'),
          for (final x in today) entry('calendar', x),
          section('進行中的專案', add: () => edit('projects')),
          for (final x in projects.where((r) => r['status'] == 'active'))
            entry('projects', x),
          section('最近紀錄'),
          for (final x in rec.take(3)) entry('records', x),
          const _Split(),
          if (list('enrollments').isNotEmpty) section('七天內截止的收藏'),
          for (final o in upcoming.where(
            (o) =>
                list('enrollments').any(
                  (r) =>
                      r['opportunity_id'] == o['id'] &&
                      ['saved', 'preparing'].contains(r['status']),
                ) &&
                DateTime.parse(o['deadline'])
                        .difference(DateUtils.dateOnly(DateTime.now()))
                        .inDays <=
                    7,
          ))
            opportunity(o),
          section('近期截止'),
          for (final o in upcoming.take(3)) opportunity(o),
        ];
      case 1:
        return [
          Wrap(
            children: [
              TextButton.icon(
                onPressed: () => setState(() => week = !week),
                icon: const Icon(Icons.date_range),
                label: Text(week ? '切換月曆' : '切換週曆'),
              ),
              TextButton(
                onPressed: () =>
                    run(() => api.download('personal.ics', 'trace.ics')),
                child: const Text('匯出 ICS'),
              ),
              TextButton(
                onPressed: syncGoogle,
                child: const Text('Google Calendar'),
              ),
            ],
          ),
          if (week) ...[
            Row(
              children: [
                IconButton(
                  tooltip: '上一週',
                  onPressed: () => setState(
                    () => day = day.subtract(const Duration(days: 7)),
                  ),
                  icon: const Icon(Icons.chevron_left),
                ),
                const Expanded(child: Center(child: Text('一週安排'))),
                IconButton(
                  tooltip: '下一週',
                  onPressed: () =>
                      setState(() => day = day.add(const Duration(days: 7))),
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
            for (int i = 1; i <= 7; i++)
              Builder(
                builder: (context) {
                  final d = day.add(Duration(days: i - day.weekday));
                  final titles = [
                    for (final x in events)
                      if (local(x['starts_at']) == date(d)) x['title'],
                    for (final x in rec)
                      if (local(x['occurred_at']) == date(d)) x['title'],
                  ];
                  return ListTile(
                    selected: date(d) == date(day),
                    title: Text("${date(d)} 週${'一二三四五六日'[i - 1]}"),
                    subtitle: Text(titles.isEmpty ? '無安排' : titles.join('、')),
                    onTap: () => setState(() => day = d),
                  );
                },
              ),
          ] else
            CalendarDatePicker(
              initialDate: day,
              firstDate: DateTime(2000),
              lastDate: DateTime(2100),
              onDateChanged: (d) => setState(() => day = d),
            ),
          section(date(day), add: () => edit('calendar')),
          for (final x in events.where(
            (x) => local(x['starts_at']) == date(day),
          ))
            entry('calendar', x),
          for (final x in rec.where(
            (x) => local(x['occurred_at']) == date(day),
          ))
            entry('records', x),
          const _Split(),
          section('所有日程'),
          for (final x in events) entry('calendar', x),
        ];
      case 2:
        return [
          if (kIsWeb)
            Card(
              child: ListTile(
                leading: const Icon(Icons.auto_stories_outlined),
                title: const Text('學習歷程製作中心'),
                subtitle: const Text('五種模板、章節編輯、附件與列印預覽'),
                trailing: const Icon(Icons.open_in_new),
                onTap: () => launchUrl(Uri.base.resolve('/studio/')),
              ),
            ),
          ListTile(
            leading: const Icon(Icons.description_outlined),
            title: const Text('匯出時間軸報告'),
            subtitle: const Text('按日期、專案及紀錄選擇 PDF 或 Word'),
            onTap: () => run(exportTimeline),
          ),
          section('個人專案', add: () => edit('projects')),
          for (final x in projects) entry('projects', x),
          const _Split(),
          section('學習時間軸', add: () => edit('records')),
          TextField(
            decoration: const InputDecoration(labelText: '標題、內容或能力標籤'),
            onChanged: (v) => setState(() => filter = v),
          ),
          Wrap(
            spacing: 8,
            children: [
              PopupMenuButton<String>(
                onSelected: (v) => setState(() => projectFilter = v),
                itemBuilder: (_) => [
                  const PopupMenuItem(value: '', child: Text('全部專案')),
                  for (final p in projects)
                    PopupMenuItem<String>(
                      value: p['id'],
                      child: Text(p['title']),
                    ),
                ],
                child: Chip(
                  label: Text(
                    projects
                            .where((p) => p['id'] == projectFilter)
                            .firstOrNull?['title'] ??
                        '全部專案',
                  ),
                ),
              ),
              PopupMenuButton<String>(
                onSelected: (v) => setState(() => tagFilter = v),
                itemBuilder: (_) => [
                  const PopupMenuItem(value: '', child: Text('全部能力')),
                  for (final t in rec.expand((r) => r['tags'] as List).toSet())
                    PopupMenuItem<String>(value: t, child: Text(t)),
                ],
                child: Chip(
                  label: Text(tagFilter.isEmpty ? '全部能力' : tagFilter),
                ),
              ),
              ActionChip(
                label: Text(period == null ? '日期區間' : '清除日期'),
                onPressed: () async {
                  final value = period == null
                      ? await showDateRangePicker(
                          context: context,
                          firstDate: DateTime(2000),
                          lastDate: DateTime(2100),
                        )
                      : null;
                  if (mounted) {
                    setState(() => period = value);
                  }
                },
              ),
            ],
          ),
          for (final x in rec.where((e) {
            final d = DateUtils.dateOnly(
              DateTime.parse(e['occurred_at']).toLocal(),
            );
            return e.toString().contains(filter) &&
                (projectFilter.isEmpty || e['project_id'] == projectFilter) &&
                (tagFilter.isEmpty || e['tags'].contains(tagFilter)) &&
                (period == null ||
                    (!d.isBefore(period!.start) && !d.isAfter(period!.end)));
          }))
            entry('records', x),
        ];
      case 3:
        return [
          TextField(
            decoration: const InputDecoration(
              prefixIcon: Icon(Icons.search),
              labelText: '搜尋活動、科別或主辦單位',
            ),
            onChanged: (v) => setState(() => query = v),
          ),
          Wrap(
            spacing: 8,
            children: [
              for (final term in {
                'camp': '營隊',
                'workshop': '研習',
                'resource': '自主學習',
                'contest': '競賽',
                '': '近期',
              }.entries)
                ChoiceChip(
                  label: Text(term.value),
                  selected: activityKind == term.key,
                  onSelected: (_) => setState(() => activityKind = term.key),
                ),
            ],
          ),
          if (query.isEmpty && (profile['interests'] ?? []).isNotEmpty) ...[
            section('依興趣推薦'),
            for (final o
                in upcoming
                    .where(
                      (o) => (profile['interests'] as List).any(
                        (i) => [o['title'], o['summary'], o['category']]
                            .join(' ')
                            .toLowerCase()
                            .contains(i.toString().toLowerCase()),
                      ),
                    )
                    .take(3))
              opportunity(o),
          ],
          section('我的收藏'),
          for (final o in list('opportunities').where(
            (o) =>
                list('enrollments').any((r) => r['opportunity_id'] == o['id']),
          ))
            opportunity(o),
          const _Split(),
          section(query.isEmpty && activityKind.isEmpty ? '近期截止' : '搜尋結果'),
          for (final o
              in query.isEmpty && activityKind.isEmpty
                  ? upcoming
                  : list('opportunities').where(
                      (x) =>
                          (activityKind.isEmpty || x['kind'] == activityKind) &&
                          x.toString().toLowerCase().contains(
                            query.toLowerCase(),
                          ),
                    ))
            opportunity(o),
        ];
      default:
        return [
          ListTile(
            leading: const Icon(Icons.person_outline),
            title: Text(
              (profile['display_name'] ?? '').toString().trim().isEmpty
                  ? '個人資料'
                  : profile['display_name'],
            ),
            subtitle: Text(
              '${profile['school'] ?? ''} ${profile['grade'] ?? ''}',
            ),
            trailing: const Icon(Icons.edit_outlined),
            onTap: () => edit('profile', old: profile),
          ),
          if (kIsWeb)
            ListTile(
              leading: const Icon(Icons.shield_outlined),
              title: const Text('帳號安全與資料復原'),
              onTap: () => launchUrl(Uri.base.resolve('/studio/#security')),
            ),
          SwitchListTile(
            title: const Text('深色模式'),
            value: Theme.of(context).brightness == Brightness.dark,
            onChanged: widget.onTheme,
          ),
          ListTile(
            leading: const Icon(Icons.archive_outlined),
            title: const Text('備份個人資料'),
            onTap: () => run(() => api.download('backup', 'trace.zip')),
          ),
          const _Split(),
          ProgressPanel(
            insights,
            projects,
            rec,
            list('goals'),
            (r) => edit('records', old: r),
          ),
          section('專案與能力證據'),
          const Text('依已整理紀錄統計。標籤次數代表紀錄頻率，不能推算錄取機率。'),
          for (final project in [
            ...projects,
            <String, dynamic>{'title': '未指定專案', 'id': null},
          ])
            Builder(
              builder: (context) {
                final related = rec
                    .where(
                      (r) =>
                          r['project_id'] == project['id'] &&
                          r['draft'] == false,
                    )
                    .toList();
                if (related.isEmpty) {
                  return const SizedBox.shrink();
                }
                final tags = <String, int>{};
                for (final r in related) {
                  for (final tag in (r['tags'] as List).toSet()) {
                    tags[tag] = (tags[tag] ?? 0) + 1;
                  }
                }
                return ExpansionTile(
                  title: Text("${project['title']} · ${related.length} 筆"),
                  subtitle: Text(
                    tags.isEmpty
                        ? '尚無能力標籤'
                        : tags.entries
                              .map((e) => '${e.key} × ${e.value}')
                              .join('、'),
                  ),
                  children: [
                    for (final r in related) ...[
                      entry('records', r),
                      FutureBuilder<dynamic>(
                        future: api.call("records/${r['id']}/evidence"),
                        builder: (c, result) {
                          if (result.hasError) {
                            return const Text('無法讀取附件');
                          }
                          if (!result.hasData) {
                            return const LinearProgressIndicator();
                          }
                          final count = (result.data as List).length;
                          return Text(
                            count == 0
                                ? '尚無附件，可補充過程照片或成果文件'
                                : '$count 個附件，可從紀錄選單查看',
                          );
                        },
                      ),
                    ],
                  ],
                );
              },
            ),
          section('升學目標', add: () => edit('goals')),
          TextButton.icon(
            icon: const Icon(Icons.school_outlined),
            label: const Text('已核對的招生條件與查詢入口'),
            onPressed: () => run(() async {
              final entries = await api.call('admissions') as List;
              if (!mounted) {
                return;
              }
              await showDialog<void>(
                context: context,
                builder: (c) => SimpleDialog(
                  title: const Text('招生資料 · 依年度及管道核對'),
                  children: [
                    for (final r in entries)
                      ExpansionTile(
                        title: Text(r['title']),
                        children: [
                          Padding(
                            padding: const EdgeInsets.all(12),
                            child: Text(
                              "${r['rule']}\n${r['review']}\n名額 ${r['seats'] ?? '未核實'} · 簡章頁 ${r['printed'] ?? '未知'}\n${r['important'] ?? '日期未核實'}",
                            ),
                          ),
                          TextButton(
                            onPressed: () => launchUrl(Uri.parse(r['source'])),
                            child: Text("官方簡章 · ${r['verified']} 核對"),
                          ),
                        ],
                      ),
                    TextButton(
                      onPressed: () => launchUrl(
                        Uri.parse(
                          'https://www.jctv.ntut.edu.tw/enter42/apply/',
                        ),
                      ),
                      child: const Text('四技二專甄選入學查詢'),
                    ),
                    TextButton(
                      onPressed: () =>
                          launchUrl(Uri.parse('https://www.cac.edu.tw/')),
                      child: const Text('大學甄選入學委員會'),
                    ),
                    TextButton(
                      onPressed: () => Navigator.pop(c),
                      child: const Text('關閉'),
                    ),
                  ],
                ),
              );
            }),
          ),
          for (final x in list('goals')) entry('goals', x),
          TextButton(
            onPressed: () => run(() async {
              await api.call('auth/logout', method: 'POST');
              api.token = null;
              email.clear();
              loginError = null;
            }),
            child: const Text('登出'),
          ),
          TextButton(
            onPressed: () async {
              final yes = await showDialog<bool>(
                context: context,
                builder: (c) => AlertDialog(
                  title: const Text('永久刪除本機帳號？'),
                  content: const Text('所有專案、紀錄與附件將一併刪除，無法復原。請先下載備份。'),
                  actions: [
                    TextButton(
                      onPressed: () => Navigator.pop(c),
                      child: const Text('取消'),
                    ),
                    TextButton(
                      onPressed: () => Navigator.pop(c, true),
                      child: const Text('確認永久刪除'),
                    ),
                  ],
                ),
              );
              if (yes == true && mounted) {
                await run(() async {
                  await api.call('account?confirm=DELETE', method: 'DELETE');
                  api.token = null;
                });
              }
            },
            child: const Text('刪除本機帳號與資料'),
          ),
        ];
    }
  }

  @override
  Widget build(BuildContext context) {
    if (restoring) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    if (api.token == null) return loginPage();
    final names = creativeMode
        ? ['首頁', '資料庫', '專題', '回顧', '製作']
        : ['首頁', '日曆', '歷程', '探索', '個人'];
    const icons = [
      Icons.home_outlined,
      Icons.calendar_month_outlined,
      Icons.timeline,
      Icons.explore_outlined,
      Icons.person_outline,
    ];
    final width = MediaQuery.sizeOf(context).width;
    final rail = width >= 760;
    final desktop = width >= 1080;
    final items = content();
    final cut = items.indexWhere((w) => w is _Split);
    void navigate(int i) => setState(() {
      tab = i;
      filter = '';
      query = '';
      activityKind = '';
    });
    Widget pane(Iterable<Widget> children, String key) => Expanded(
      child: ListView(
        primary: false,
        key: ValueKey('$tab-$key'),
        padding: const EdgeInsets.fromLTRB(24, 12, 24, 96),
        children: children.toList(),
      ),
    );
    return Scaffold(
      appBar: AppBar(
        title: Text(
          tab == 0 ? 'Trace.' : names[tab],
          style: const TextStyle(fontWeight: FontWeight.w900),
        ),
        actions: [
          IconButton(
            tooltip: '重新載入資料',
            onPressed: busy ? null : () => run(reload),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: Column(
        children: [
          if (busy) const LinearProgressIndicator(),
          Expanded(
            child: Row(
              children: [
                if (rail) ...[
                  NavigationRail(
                    extended: width >= 1240,
                    selectedIndex: tab,
                    onDestinationSelected: navigate,
                    labelType: width >= 1240
                        ? NavigationRailLabelType.none
                        : NavigationRailLabelType.all,
                    destinations: [
                      for (int i = 0; i < 5; i++)
                        NavigationRailDestination(
                          icon: Icon(icons[i]),
                          label: Text(names[i]),
                        ),
                    ],
                  ),
                  const VerticalDivider(width: 1),
                ],
                Expanded(
                  child: Center(
                    child: ConstrainedBox(
                      constraints: BoxConstraints(
                        maxWidth: desktop ? 1400 : 760,
                      ),
                      child: Row(
                        children: [
                          if (desktop && cut >= 0) ...[
                            pane(items.take(cut), 'left'),
                            const VerticalDivider(width: 1),
                            pane(items.skip(cut + 1), 'right'),
                          ] else
                            pane(items, 'main'),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        tooltip: '新增學習紀錄',
        onPressed: busy ? null : () => edit('records'),
        child: const Icon(Icons.add),
      ),
      bottomNavigationBar: rail
          ? null
          : NavigationBar(
              selectedIndex: tab,
              onDestinationSelected: navigate,
              destinations: [
                for (int i = 0; i < 5; i++)
                  NavigationDestination(icon: Icon(icons[i]), label: names[i]),
              ],
            ),
    );
  }
}

class _Split extends StatelessWidget {
  const _Split();
  @override
  Widget build(BuildContext context) => const SizedBox.shrink();
}
