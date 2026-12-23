// [OWNER: M1] Co bat/tat tinh nang theo 2 nhip phat hanh CH Play (T-M1-06)
class FeatureFlags {
  FeatureFlags._();

  /// Ban Full v1.2.0+5 mac dinh false de mo day du 26 tinh nang Production.
  /// Truyen `--dart-define=MVP_CLOSED_TESTING=true` neu can build lai che do MVP Closed Testing.
  static const bool isMvpClosedTesting = bool.fromEnvironment(
    'MVP_CLOSED_TESTING',
    defaultValue: false,
  );

  /// Da bat mac dinh tu ban Full v1.2.0+5 (Health Connect & Foreground Service Health).
  /// Truyen `--dart-define=ENABLE_HEALTH_CONNECT=false` neu can tam tat khi kiem thu.
  static const bool enableHealthConnect = bool.fromEnvironment(
    'ENABLE_HEALTH_CONNECT',
    defaultValue: true,
  );
}
