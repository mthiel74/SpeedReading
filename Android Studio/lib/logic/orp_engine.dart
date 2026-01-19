class ORPEngine {
  /// Calculates the Optimal Recognition Point index
  static int getPivotIndex(String word) {
    // Strip punctuation for calculation
    int length = word.replaceAll(RegExp(r'[^\w]'), '').length;

    if (length <= 1) return 0;
    if (length <= 5) return 1;
    if (length <= 9) return 2;
    if (length <= 13) return 3;
    return 4;
  }

  /// Calculates delay multiplier for natural reading rhythm
  static double getDelayMultiplier(String word) {
    double multiplier = 1.0;

    // Pause for punctuation
    if (word.endsWith('.') || word.endsWith('!') || word.endsWith('?')) {
      multiplier = 2.0; // Long pause
    } else if (word.endsWith(',') || word.endsWith(';') || word.endsWith(':')) {
      multiplier = 1.5; // Short pause
    }

    // Slow down for long words
    if (word.length > 10) {
      multiplier *= 1.2;
    }

    return multiplier;
  }
}