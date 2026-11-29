// Widget tests cover the Flutter/native contract only, not Android persistence or radio.
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:rescue_link/main.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  Map<String, dynamic>? submitted;
  Map<String, dynamic>? currentAccount;
  bool rejectSave = false;

  setUp(() {
    submitted = null;
    currentAccount = null;
    rejectSave = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(native, (call) async {
      switch (call.method) {
        case 'getSettings':
          return <String, dynamic>{};
        case 'saveAuthServer':
        case 'saveSettings':
          return true;
        case 'accountState':
          return currentAccount;
        case 'registerAccount':
        case 'loginAccount':
          currentAccount = {
            'user_id': '12345678-1234-4234-8234-123456789012',
            'username': 'demo.user',
            'expires_at': DateTime.now().millisecondsSinceEpoch ~/ 1000 + 28800
          };
          return currentAccount;
        case 'logoutAccount':
          currentAccount = null;
          return true;
        case 'myRequests':
          return jsonEncode({
            'items': [
              {
                'message_id': 'a' * 64,
                'status': 'ASSIGNED',
                'assigned_team': 'Đội diễn tập 1',
                'priority': 1,
                'location_text': 'Điểm A',
                'received_at_ms': DateTime.now().millisecondsSinceEpoch
              }
            ],
            'total': 1
          });
        case 'state':
          return jsonEncode({'messages': [], 'pending': [], 'peers': {}});
        case 'createSOS':
          if (rejectSave)
            throw PlatformException(code: 'FULL', message: 'Bộ nhớ đầy');
          submitted =
              jsonDecode(call.arguments as String) as Map<String, dynamic>;
          return 'a' * 64;
        default:
          throw MissingPluginException(call.method);
      }
    });
  });

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(native, null);
  });

  Future<void> open(WidgetTester tester, {bool signedIn = true}) async {
    if (signedIn) {
      currentAccount = {
        'user_id': '12345678-1234-4234-8234-123456789012',
        'username': 'demo.user',
        'expires_at': DateTime.now().millisecondsSinceEpoch ~/ 1000 + 28800
      };
    }
    tester.view.physicalSize = const Size(1200, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(const RescueApp());
    await tester.pumpAndSettle();
  }

  Future<void> save(WidgetTester tester) async {
    final button = find.widgetWithText(FilledButton, 'LƯU SOS DIỄN TẬP');
    await tester.ensureVisible(button);
    await tester.tap(button);
    await tester.pumpAndSettle();
  }

  testWidgets('rejects empty and invalid people count before native save',
      (tester) async {
    await open(tester);
    await save(tester);
    expect(submitted, isNull);
    expect(find.text('Nhập ít nhất 3 ký tự'), findsOneWidget);
    expect(
        find.text('Nhập mô tả để vẫn tìm được khi thiếu GPS'), findsOneWidget);
    await tester.enterText(
        find.byType(TextFormField).at(0), 'Diễn tập cần giúp');
    await tester.enterText(find.byType(TextFormField).at(1), '0');
    await tester.enterText(find.byType(TextFormField).at(2), 'Điểm A');
    await save(tester);
    expect(submitted, isNull);
    expect(find.text('Nhập từ 1 đến 1000'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets(
      'passes trimmed SOS fields and distinguishes local save from receipt',
      (tester) async {
    await open(tester);
    await tester.enterText(
        find.byType(TextFormField).at(0), '  Diễn tập cần sơ tán  ');
    await tester.enterText(find.byType(TextFormField).at(1), '3');
    await tester.enterText(find.byType(TextFormField).at(2), '  Điểm A  ');
    await save(tester);
    expect(submitted, {
      'text': 'Diễn tập cần sơ tán',
      'location_text': 'Điểm A',
      'priority': 2,
      'people_count': 3,
      'needs': ['evacuation']
    });
    expect(find.text('Tin đang được tiếp sức'), findsOneWidget);
    expect(
        find.text(
            'Đã lưu SOS trên máy. Chưa có nghĩa trung tâm hoặc đội cứu hộ đã nhận.'),
        findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('native save failure keeps form and reports failure',
      (tester) async {
    rejectSave = true;
    await open(tester);
    await tester.enterText(
        find.byType(TextFormField).at(0), 'Diễn tập cần giúp');
    await tester.enterText(find.byType(TextFormField).at(2), 'Điểm A');
    await save(tester);
    expect(find.text('Bộ nhớ đầy'), findsOneWidget);
    expect(find.text('Tin đang được tiếp sức'), findsNothing);
    expect(submitted, isNull);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets(
      'registers an app user and keeps account screen separate from offline SOS',
      (tester) async {
    await open(tester, signedIn: false);
    expect(find.text('Đăng nhập để tiếp tục'), findsOneWidget);
    expect(find.text('Gửi một lời nhờ giúp.'), findsNothing);
    await tester.tap(find.text('Chưa có tài khoản? Tạo tài khoản'));
    await tester.pumpAndSettle();
    await tester.enterText(
        find.byType(TextField).at(0), 'http://127.0.0.1:18080');
    await tester.enterText(find.byType(TextField).at(1), 'demo.user');
    await tester.enterText(
        find.byType(TextField).at(2), 'safe-demo-password-12');
    await tester.tap(find.widgetWithText(FilledButton, 'Tạo tài khoản'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Tài khoản').last);
    await tester.pumpAndSettle();
    expect(find.text('Người dùng: demo.user'), findsOneWidget);
    expect(find.text('Đã phân công'), findsOneWidget);
    expect(find.textContaining('Đội diễn tập 1'), findsOneWidget);
    expect(find.text('Đăng xuất trên thiết bị này'), findsOneWidget);
    await tester.tap(find.text('Tạo SOS').last);
    await tester.pumpAndSettle();
    await tester.enterText(
        find.byType(TextFormField).at(0), 'Diễn tập cần giúp');
    await tester.enterText(find.byType(TextFormField).at(2), 'Điểm A');
    await save(tester);
    expect(submitted?['text'], 'Diễn tập cần giúp');
    await tester.pumpWidget(const SizedBox());
  });
}
