part of 'main.dart';

class ProgressPanel extends StatelessWidget {
  const ProgressPanel(
    this.data,
    this.projects,
    this.records,
    this.goals,
    this.open, {
    super.key,
  });
  final RowData data;
  final List<RowData> projects, records, goals;
  final void Function(RowData) open;

  @override
  Widget build(BuildContext context) {
    final months = (data['months'] ?? {}) as Map;
    final links = data['links'] ?? [];
    final gaps = data['gaps'] ?? [];
    String project(String key) =>
        projects.where((p) => p['id'] == key).firstOrNull?['title'] ?? '未指定';
    Widget source(dynamic row, String detail) => ListTile(
      title: Text(row['title']),
      subtitle: Text(detail),
      trailing: const Icon(Icons.open_in_new),
      onTap: () {
        final r = records.where((x) => x['id'] == row['id']).firstOrNull;
        if (r != null) {
          open(r);
        }
      },
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ExpansionTile(
          title: const Text('能力成長紀錄'),
          subtitle: Text('${months.length} 個月 · 已整理紀錄的標籤頻率'),
          children: [
            if (months.isEmpty) const Text('請先取消勾選「保留為草稿」並儲存紀錄。'),
            for (final month in months.entries)
              ListTile(
                title: Text(month.key),
                subtitle: Wrap(
                  spacing: 6,
                  children: [
                    for (final e in (month.value as Map).entries)
                      Chip(label: Text('${e.key} × ${e.value}')),
                  ],
                ),
              ),
          ],
        ),
        ExpansionTile(
          title: const Text('專案關聯圖'),
          subtitle: const Text('依共同能力標籤連結，點選專案查看紀錄'),
          children: [
            if (links.isEmpty) const Text('兩個專案有共同標籤時會顯示連結。'),
            for (final edge in links)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Row(
                  children: [
                    for (final key in ['a', 'b']) ...[
                      if (key == 'b')
                        Expanded(
                          child: Column(
                            children: [
                              Text(
                                edge['tags'].join('、'),
                                textAlign: TextAlign.center,
                              ),
                              const Divider(thickness: 2),
                            ],
                          ),
                        ),
                      Expanded(
                        child: OutlinedButton(
                          onPressed: () => showDialog<void>(
                            context: context,
                            builder: (c) => SimpleDialog(
                              title: Text(project(edge[key])),
                              children: [
                                for (final r in records.where(
                                  (r) =>
                                      r['project_id'] == edge[key] &&
                                      r['draft'] == false,
                                ))
                                  SimpleDialogOption(
                                    onPressed: () {
                                      Navigator.pop(c);
                                      open(r);
                                    },
                                    child: Text(r['title']),
                                  ),
                              ],
                            ),
                          ),
                          child: Text(project(edge[key])),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
          ],
        ),
        ExpansionTile(
          title: Text('待補資料 · ${gaps.length} 筆'),
          subtitle: const Text('系統依欄位與附件檢查，未判定證據真偽'),
          children: [for (final g in gaps) source(g, g['missing'].join('、'))],
        ),
        for (final goal in data['goals'] ?? [])
          ExpansionTile(
            title: Text(
              '科系對照 · ${goals.where((g) => g['id'] == goal['id']).firstOrNull?['department'] ?? ''}',
            ),
            children: [
              if (goal['official'] != null) ...[
                Text(goal['official']['title']),
                Text(goal['official']['rule']),
                Text(goal['official']['review'] ?? ''),
                TextButton(
                  onPressed: () =>
                      launchUrl(Uri.parse(goal['official']['source'])),
                  child: Text("查閱官方簡章 · ${goal['official']['verified']} 核對"),
                ),
              ] else
                const Text('此校系、年度與管道沒有已核實的官方條件。'),
              const Text('系統以文字和標籤比對，未判定資格或錄取機率。'),
              if (goal['matches'].isEmpty)
                Text(
                  goal['topics'].isEmpty
                      ? '尚無適用的對照詞彙。'
                      : '可整理相關實作，並附過程證據。參考方向有 ${goal['topics'].join('、')}',
                ),
              for (final p in goal['plan'] ?? [])
                ListTile(leading: const Icon(Icons.checklist), title: Text(p)),
              for (final a in goal['recommendations'] ?? [])
                ListTile(
                  title: Text(a['title']),
                  subtitle: Text(
                    "符合科系主題或興趣：${a['reason']} · 截止 ${a['deadline']}，資格請核對公告",
                  ),
                  trailing: const Icon(Icons.open_in_new),
                  onTap: () {
                    final u = Uri.tryParse(a['url']);
                    if (u != null && ['http', 'https'].contains(u.scheme)) {
                      launchUrl(u);
                    }
                  },
                ),
              for (final m in goal['matches'])
                source(m, "${m['terms'].join('、')} · ${m['evidence']} 份附件"),
            ],
          ),
      ],
    );
  }
}
