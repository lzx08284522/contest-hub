import 'dart:async';
import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';
import 'package:image_picker/image_picker.dart';
import 'package:record/record.dart';
import 'package:file_picker/file_picker.dart';

import 'api.dart';

Uint8List waveFile(Uint8List pcm) {
  final bytes = Uint8List(44 + pcm.length);
  final h = ByteData.sublistView(bytes);
  void word(int i, String s) => bytes.setAll(i, s.codeUnits);
  void u16(int i, int n) => h.setUint16(i, n, Endian.little);
  void u32(int i, int n) => h.setUint32(i, n, Endian.little);
  word(0, 'RIFF');
  u32(4, 36 + pcm.length);
  word(8, 'WAVEfmt ');
  u32(16, 16);
  u16(20, 1);
  u16(22, 1);
  u32(24, 16000);
  u32(28, 32000);
  u16(32, 2);
  u16(34, 16);
  word(36, 'data');
  u32(40, pcm.length);
  bytes.setAll(44, pcm);
  return bytes;
}

Future<String?> capture(
  BuildContext context,
  TraceApi api,
  String id,
  String kind,
) async {
  if (kind == 'camera') {
    final image = await ImagePicker().pickImage(
      source: ImageSource.camera,
      maxWidth: 1600,
      maxHeight: 1600,
      imageQuality: 84,
    );
    if (image == null) return null;
    return api.upload(id, await image.readAsBytes(), image.name);
  }
  final recorder = AudioRecorder();
  try {
    if (!await recorder.hasPermission()) {
      throw Exception('沒有麥克風權限，仍可上傳 WAV。');
    }
    final stream = await recorder.startStream(
      const RecordConfig(
        encoder: AudioEncoder.pcm16bits,
        sampleRate: 16000,
        numChannels: 1,
      ),
    );
    final data = BytesBuilder();
    final done = Completer<void>();
    final sub = stream.listen((chunk) {
      if (data.length + chunk.length <= 9500000) {
        data.add(chunk);
      }
    }, onDone: done.complete);
    if (!context.mounted) {
      await sub.cancel();
      return null;
    }
    final save = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (c) => _Recording(),
    );
    await recorder.stop();
    await done.future.timeout(const Duration(seconds: 2), onTimeout: () {});
    await sub.cancel();
    if (save != true || data.isEmpty) return null;
    return await api.upload(id, waveFile(data.takeBytes()), 'voice.wav');
  } finally {
    await recorder.dispose();
  }
}

class CapturedInput {
  CapturedInput(this.bytes, this.filename, this.kind, {this.extra = const []});
  final Uint8List bytes;
  final String filename;
  final String kind;
  final List<CapturedInput> extra;
}

/// Collects media before any database record is created.
Future<CapturedInput?> collectInput(BuildContext context, String kind) async {
  if (kind == 'camera' || kind == 'gallery') {
    final image = await ImagePicker().pickImage(
      source: kind == 'camera' ? ImageSource.camera : ImageSource.gallery,
      maxWidth: 1600, maxHeight: 1600, imageQuality: 84,
    );
    if (image == null) return null;
    return CapturedInput(await image.readAsBytes(), image.name, 'image');
  }
  if (kind == 'file') {
    final result = await FilePicker.pickFiles();
    if (result.isEmpty) return null;
    final f = result.single;
    final first = CapturedInput(await f.readAsBytes(), f.name, 'file');
    final rest = <CapturedInput>[];
    for (final other in result.skip(1)) {
      rest.add(CapturedInput(await other.readAsBytes(), other.name, 'file'));
    }
    return CapturedInput(first.bytes, first.filename, 'file', extra: rest);
  }
  final recorder = AudioRecorder();
  try {
    if (!await recorder.hasPermission()) throw Exception('沒有麥克風權限');
    final stream = await recorder.startStream(const RecordConfig(encoder: AudioEncoder.pcm16bits, sampleRate: 16000, numChannels: 1));
    final data = BytesBuilder();
    final sub = stream.listen((chunk) { if (data.length + chunk.length <= 9500000) data.add(chunk); });
    final save = await showDialog<bool>(context: context, barrierDismissible: false, builder: (_) => _Recording());
    await recorder.stop(); await sub.cancel();
    if (save != true || data.isEmpty) return null;
    return CapturedInput(waveFile(data.takeBytes()), 'voice.wav', 'audio');
  } finally { await recorder.dispose(); }
}

class _Recording extends StatefulWidget {
  @override
  State<_Recording> createState() => _RecordingState();
}

class _RecordingState extends State<_Recording> {
  int seconds = 0;
  late final Timer timer;
  @override
  void initState() {
    super.initState();
    timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (t.tick >= 270) {
        t.cancel();
        Navigator.pop(context, true);
      } else {
        setState(() => seconds = t.tick);
      }
    });
  }

  @override
  void dispose() {
    timer.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text('錄音中 · $seconds 秒'),
    content: const Text('最長 270 秒。停止後先保存錄音，再嘗試離線轉錄。'),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context, false),
        child: const Text('取消'),
      ),
      FilledButton(
        onPressed: () => Navigator.pop(context, true),
        child: const Text('停止並儲存'),
      ),
    ],
  );
}

Future<bool> reviewJob(
  BuildContext context,
  TraceApi api,
  RowData row,
  String? audio,
) async {
  final job = await api.call(
    "records/${row['id']}/${audio == null ? 'organize' : 'transcribe/$audio'}",
    method: 'POST',
  );
  if (job['state'] == 'failed') {
    throw Exception(job['error']);
  }
  if (!context.mounted) return false;
  final out = job['output'];
  String learning = out['learning'];
  String tags = (out['tags'] as List).join('，');
  final ok = await showDialog<bool>(
    context: context,
    builder: (c) => AlertDialog(
      title: Text(audio == null ? '原文摘錄建議' : '離線語音轉錄'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('確認後才會取代學習內容與標籤。原始紀錄會保留。\n${row["learning"]}'),
            TextFormField(
              initialValue: learning,
              maxLines: 5,
              decoration: const InputDecoration(labelText: '學習內容'),
              onChanged: (v) => learning = v,
            ),
            TextFormField(
              initialValue: tags,
              decoration: const InputDecoration(labelText: '能力標籤'),
              onChanged: (v) => tags = v,
            ),
            for (final q in out['questions']) Text(q),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(c, false),
          child: const Text('不採用'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(c, true),
          child: const Text('確認採用'),
        ),
      ],
    ),
  );
  if (ok != true) return false;
  await api.call(
    "ai/jobs/${job['id']}/confirm",
    method: 'POST',
    body: {
      'learning': learning,
      'tags': tags
          .split(RegExp('[,，]'))
          .map((s) => s.trim())
          .where((s) => s.isNotEmpty)
          .toList(),
    },
  );
  return true;
}
