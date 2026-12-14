import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trace_mobile/main.dart';

void main() {
  testWidgets('starts signed out and can switch to registration', (
    tester,
  ) async {
    await tester.pumpWidget(const TraceApp());
    expect(find.text('Trace.'), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);
    await tester.tap(find.text('第一次使用？註冊帳號'));
    await tester.pumpAndSettle();
    expect(find.text('建立帳號'), findsOneWidget);
  });
}
