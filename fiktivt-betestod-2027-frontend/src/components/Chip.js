// A filter chip (pill). Selected chips are filled lime and also marked with a check,
// so colour is not the only signal.
import { Pressable, StyleSheet, Text } from 'react-native';
import { colors, focusRing, font, radius, space } from '../theme';

export default function Chip({ label, selected = false, onPress }) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={({ hovered, focused }) => [
        styles.chip,
        selected ? styles.selected : hovered && styles.hover,
        focused && focusRing,
      ]}
    >
      <Text style={[styles.text, selected && styles.selectedText]}>
        {selected ? '✓ ' : ''}
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  chip: {
    borderWidth: 1,
    borderColor: colors.primary,
    borderRadius: radius.tag,
    backgroundColor: colors.inputBg,
    paddingVertical: space.s060,
    paddingHorizontal: space.s080,
  },
  hover: { backgroundColor: colors.rowHover },
  selected: { backgroundColor: colors.primary },
  text: { fontFamily: font.family, fontSize: font.size090, fontWeight: font.demibold, color: colors.primaryText },
  selectedText: { color: colors.onPrimary },
});
