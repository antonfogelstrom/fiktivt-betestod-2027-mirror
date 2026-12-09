// Pill-ish button: variant "primary" is filled lime with dark text; the default is an outlined lime button.
import { Pressable, StyleSheet, Text } from 'react-native';
import { colors, focusRing, font, radius, space } from '../theme';

export default function Button({ title, onPress, variant = 'secondary', disabled = false, compact = false }) {
  const primary = variant === 'primary';
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed, hovered, focused }) => [
        styles.base,
        compact && styles.compact,
        primary ? styles.primary : styles.secondary,
        hovered && !disabled && (primary ? styles.primaryHover : styles.secondaryHover),
        pressed && !disabled && styles.pressed,
        focused && focusRing,
        disabled && styles.disabled,
      ]}
    >
      <Text style={[styles.text, primary ? styles.primaryText : styles.secondaryText, disabled && styles.disabledText]}>
        {title}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    borderWidth: 2,
    borderRadius: radius.r020,
    paddingVertical: space.s080,
    paddingHorizontal: space.s090,
    alignItems: 'center',
    justifyContent: 'center',
    alignSelf: 'flex-start',
  },
  compact: { paddingVertical: space.s060, paddingHorizontal: space.s080 },
  primary: { backgroundColor: colors.primary, borderColor: colors.primary },
  primaryHover: { backgroundColor: colors.heading, borderColor: colors.heading },
  secondary: { backgroundColor: 'transparent', borderColor: colors.primary },
  secondaryHover: { backgroundColor: colors.rowHover },
  pressed: { opacity: 0.85 },
  disabled: { backgroundColor: colors.gray010, borderColor: colors.gray030 },
  text: { fontFamily: font.family, fontSize: font.size100, fontWeight: font.demibold, lineHeight: font.size100 * 1.5 },
  primaryText: { color: colors.onPrimary },
  secondaryText: { color: colors.primaryText },
  disabledText: { color: colors.gray060 },
});
