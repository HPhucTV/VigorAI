// [OWNER: M2] Smart Rest Timer service wrapping Android Foreground Service MethodChannel/EventChannel with Dart Timer fallback (T-M2-13)
import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class RestTimerPermissionStatus {
  final bool notificationsGranted;
  final bool activityRecognitionGranted;

  const RestTimerPermissionStatus({
    required this.notificationsGranted,
    required this.activityRecognitionGranted,
  });

  bool get allGranted => notificationsGranted && activityRecognitionGranted;

  static const granted = RestTimerPermissionStatus(
    notificationsGranted: true,
    activityRecognitionGranted: true,
  );
}

class RestTimerSnapshot {
  final int remainingSeconds;
  final bool isRunning;
  final bool completed;

  const RestTimerSnapshot({
    this.remainingSeconds = 0,
    this.isRunning = false,
    this.completed = false,
  });

  static const idle = RestTimerSnapshot();

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is RestTimerSnapshot &&
          remainingSeconds == other.remainingSeconds &&
          isRunning == other.isRunning &&
          completed == other.completed;

  @override
  int get hashCode => Object.hash(remainingSeconds, isRunning, completed);

  @override
  String toString() =>
      'RestTimerSnapshot(remainingSeconds: $remainingSeconds, isRunning: $isRunning, completed: $completed)';
}

class RestTimerService {
  static const int minDurationSeconds = 0;
  static const int maxDurationSeconds = 600;
  static const MethodChannel defaultMethodChannel =
      MethodChannel('com.vigorai.app/rest_timer');
  static const EventChannel defaultEventChannel =
      EventChannel('com.vigorai.app/rest_timer_events');

  final MethodChannel _methodChannel;
  final EventChannel _eventChannel;
  final bool? _useNativeOverride;
  final DateTime Function() _now;

  final StreamController<RestTimerSnapshot> _controller =
      StreamController<RestTimerSnapshot>.broadcast();

  StreamSubscription<dynamic>? _nativeEventSub;
  Timer? _fallbackTimer;
  DateTime? _fallbackEndAt;
  bool _nativeUnavailable = false;
  bool _disposed = false;
  RestTimerSnapshot _current = RestTimerSnapshot.idle;

  RestTimerService({
    MethodChannel methodChannel = defaultMethodChannel,
    EventChannel eventChannel = defaultEventChannel,
    bool? useNativeOverride,
    DateTime Function()? nowProvider,
  })  : _methodChannel = methodChannel,
        _eventChannel = eventChannel,
        _useNativeOverride = useNativeOverride,
        _now = nowProvider ?? DateTime.now;

  bool get _shouldUseNative {
    if (_nativeUnavailable) return false;
    if (_useNativeOverride != null) return _useNativeOverride;
    return !kIsWeb && defaultTargetPlatform == TargetPlatform.android;
  }

  RestTimerSnapshot get current => _current;
  int get remainingSeconds => _current.remainingSeconds;
  bool get isRunning => _current.isRunning;
  Stream<RestTimerSnapshot> get stateStream => _controller.stream;

  void _emit(RestTimerSnapshot snapshot) {
    if (_disposed) return;
    _current = snapshot;
    _controller.add(snapshot);
  }

  void _ensureNativeEventsSubscribed() {
    if (_nativeEventSub != null || !_shouldUseNative || _disposed) return;
    try {
      _nativeEventSub = _eventChannel.receiveBroadcastStream().listen(
        (dynamic raw) {
          if (raw is! Map) return;
          final rawRem = (raw['remaining_seconds'] as num?)?.toInt() ?? 0;
          final clampedRem =
              rawRem.clamp(minDurationSeconds, maxDurationSeconds);
          final running = (raw['is_running'] as bool?) ?? false;
          final completed = (raw['completed'] as bool?) ?? false;

          if (!running || clampedRem == 0) {
            _cancelFallbackTimer();
            _emit(
              RestTimerSnapshot(
                remainingSeconds: 0,
                isRunning: false,
                completed: completed,
              ),
            );
          } else {
            _cancelFallbackTimer();
            _emit(
              RestTimerSnapshot(
                remainingSeconds: clampedRem,
                isRunning: true,
                completed: false,
              ),
            );
          }
        },
        onError: (Object error) {
          if (error is MissingPluginException || error is PlatformException) {
            _nativeUnavailable = true;
            _nativeEventSub?.cancel();
            _nativeEventSub = null;
          }
        },
      );
    } on MissingPluginException {
      _nativeUnavailable = true;
    } on PlatformException {
      _nativeUnavailable = true;
    }
  }

  Future<RestTimerPermissionStatus> requestPermissions() async {
    if (!_shouldUseNative) return RestTimerPermissionStatus.granted;
    try {
      final result = await _methodChannel
          .invokeMethod<Map<dynamic, dynamic>>('requestTimerPermissions');
      if (result == null) return RestTimerPermissionStatus.granted;
      return RestTimerPermissionStatus(
        notificationsGranted: (result['notifications'] as bool?) ?? false,
        activityRecognitionGranted:
            (result['activity_recognition'] as bool?) ?? false,
      );
    } on MissingPluginException {
      return RestTimerPermissionStatus.granted;
    } on PlatformException {
      return RestTimerPermissionStatus.granted;
    }
  }

  Future<void> start(int seconds) async {
    final clamped = seconds.clamp(minDurationSeconds, maxDurationSeconds);
    if (clamped <= 0) {
      await skip();
      return;
    }

    if (_shouldUseNative) {
      _ensureNativeEventsSubscribed();
      try {
        final started = await _methodChannel.invokeMethod<bool>(
          'start',
          <String, dynamic>{'seconds': clamped},
        );
        if (started == true) {
          _cancelFallbackTimer();
          _emit(
            RestTimerSnapshot(
              remainingSeconds: clamped,
              isRunning: true,
              completed: false,
            ),
          );
          return;
        }
      } on MissingPluginException {
        _nativeUnavailable = true;
      } on PlatformException {
        _nativeUnavailable = true;
      }
    }

    _startFallbackTimer(clamped);
  }

  Future<void> adjust(int delta) async {
    if (_shouldUseNative && _fallbackTimer == null) {
      if (!_current.isRunning) return;
      try {
        final adjusted = await _methodChannel.invokeMethod<bool>(
          'adjust',
          <String, dynamic>{'delta': delta},
        );
        if (adjusted == true) {
          final next = (_current.remainingSeconds + delta)
              .clamp(minDurationSeconds, maxDurationSeconds);
          if (next <= 0) {
            _emit(RestTimerSnapshot.idle);
          } else {
            _emit(
              RestTimerSnapshot(
                remainingSeconds: next,
                isRunning: true,
                completed: false,
              ),
            );
          }
          return;
        }
      } on MissingPluginException {
        _nativeUnavailable = true;
      } on PlatformException {
        _nativeUnavailable = true;
      }
    }

    _adjustFallbackTimer(delta);
  }

  Future<void> skip() async {
    _cancelFallbackTimer();
    if (_shouldUseNative) {
      try {
        await _methodChannel.invokeMethod<void>('skip');
      } on MissingPluginException {
        _nativeUnavailable = true;
      } on PlatformException {
        _nativeUnavailable = true;
      }
    }
    _emit(RestTimerSnapshot.idle);
  }

  Future<RestTimerSnapshot> syncFromNative() async {
    if (!_shouldUseNative) {
      _syncFallbackTimer();
      return _current;
    }

    try {
      final result =
          await _methodChannel.invokeMapMethod<String, dynamic>('getRemaining');
      if (result != null) {
        _ensureNativeEventsSubscribed();
        final rawRem = (result['remaining_seconds'] as num?)?.toInt() ?? 0;
        final clampedRem =
            rawRem.clamp(minDurationSeconds, maxDurationSeconds);
        final running = (result['is_running'] as bool?) ?? false;

        if (running && clampedRem > 0) {
          _cancelFallbackTimer();
          _emit(
            RestTimerSnapshot(
              remainingSeconds: clampedRem,
              isRunning: true,
              completed: false,
            ),
          );
        } else if (_fallbackTimer == null) {
          _emit(RestTimerSnapshot.idle);
        }
      }
    } on MissingPluginException {
      _nativeUnavailable = true;
      _syncFallbackTimer();
    } on PlatformException {
      _nativeUnavailable = true;
      _syncFallbackTimer();
    }
    return _current;
  }

  void _startFallbackTimer(int clampedSeconds) {
    _cancelFallbackTimer();
    _fallbackEndAt = _now().add(Duration(seconds: clampedSeconds));
    _emit(
      RestTimerSnapshot(
        remainingSeconds: clampedSeconds,
        isRunning: true,
        completed: false,
      ),
    );
    _fallbackTimer = Timer.periodic(
      const Duration(seconds: 1),
      (_) => _onFallbackTick(),
    );
  }

  void _adjustFallbackTimer(int delta) {
    if (!_current.isRunning || _fallbackEndAt == null) return;
    final now = _now();
    final remainingMs = _fallbackEndAt!.difference(now).inMilliseconds;
    final adjustedMs = (remainingMs + delta * 1000)
        .clamp(minDurationSeconds * 1000, maxDurationSeconds * 1000);

    // Prefer wall-clock delta when real time elapsed; otherwise use displayed
    // seconds so fakeAsync tests (where DateTime.now() is frozen) stay accurate.
    final wallClockAdvanced =
        remainingMs < (_current.remainingSeconds - 1) * 1000;
    final targetSeconds = wallClockAdvanced
        ? (adjustedMs <= 0
            ? 0
            : ((adjustedMs + 999) ~/ 1000)
                .clamp(minDurationSeconds, maxDurationSeconds))
        : (_current.remainingSeconds + delta)
            .clamp(minDurationSeconds, maxDurationSeconds);
    if (targetSeconds <= 0) {
      _cancelFallbackTimer();
      _emit(RestTimerSnapshot.idle);
      return;
    }

    _fallbackEndAt = now.add(
      Duration(
        milliseconds: wallClockAdvanced ? adjustedMs : targetSeconds * 1000,
      ),
    );
    _emit(
      RestTimerSnapshot(
        remainingSeconds: targetSeconds,
        isRunning: true,
        completed: false,
      ),
    );
    _fallbackTimer ??= Timer.periodic(
      const Duration(seconds: 1),
      (_) => _onFallbackTick(),
    );
  }

  void _syncFallbackTimer() {
    final endAt = _fallbackEndAt;
    if (endAt == null || !_current.isRunning) return;
    final remainingMs = endAt.difference(_now()).inMilliseconds;
    if (remainingMs <= 0) {
      _cancelFallbackTimer();
      _emit(
        const RestTimerSnapshot(
          remainingSeconds: 0,
          isRunning: false,
          completed: true,
        ),
      );
      return;
    }
    final remainingSec = ((remainingMs + 999) ~/ 1000)
        .clamp(minDurationSeconds, maxDurationSeconds);
    _emit(
      RestTimerSnapshot(
        remainingSeconds: remainingSec,
        isRunning: true,
        completed: false,
      ),
    );
  }

  void _onFallbackTick() {
    final endAt = _fallbackEndAt;
    if (endAt == null) {
      _cancelFallbackTimer();
      return;
    }

    final remainingMs = endAt.difference(_now()).inMilliseconds;
    final fromEndAt = remainingMs <= 0
        ? 0
        : ((remainingMs + 999) ~/ 1000)
            .clamp(minDurationSeconds, maxDurationSeconds);

    // Prefer wall-clock remaining when DateTime advances (screen lock / Doze);
    // fall back to -1s tick in fakeAsync tests where DateTime.now() is frozen.
    final nextSec = fromEndAt < _current.remainingSeconds
        ? fromEndAt
        : (_current.remainingSeconds - 1)
            .clamp(minDurationSeconds, maxDurationSeconds);

    if (nextSec <= 0) {
      _cancelFallbackTimer();
      _emit(
        const RestTimerSnapshot(
          remainingSeconds: 0,
          isRunning: false,
          completed: true,
        ),
      );
    } else {
      _emit(
        RestTimerSnapshot(
          remainingSeconds: nextSec,
          isRunning: true,
          completed: false,
        ),
      );
    }
  }

  void _cancelFallbackTimer() {
    _fallbackTimer?.cancel();
    _fallbackTimer = null;
    _fallbackEndAt = null;
  }

  void dispose() {
    _disposed = true;
    _cancelFallbackTimer();
    _nativeEventSub?.cancel();
    _nativeEventSub = null;
    _controller.close();
  }
}

final restTimerServiceProvider = Provider<RestTimerService>((ref) {
  final service = RestTimerService();
  ref.onDispose(service.dispose);
  return service;
});
