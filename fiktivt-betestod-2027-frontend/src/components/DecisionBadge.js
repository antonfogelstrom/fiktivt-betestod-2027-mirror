// The decision as a pill: green BEVILJAD, amber DELVIS, red AVSLAG.
// The Swedish word is always shown, so colour is never the only signal (spec 7.4).
import { StyleSheet, Text, View } from 'react-native';
import { colors, font, radius, space } from '../theme';

const VARIANTS = {
  BEVILJAD: { backgroundColor: colors.greenLight, borderColor: colors.ok, color: colors.ok },
  DELVIS: { backgroundColor: colors.brownLight, borderColor: colors.orangeDark, color: colors.orangeDark },
  AVSLAG: { backgroundColor: colors.redLight, borderColor: colors.redDark, color: colors.redDark },
};

export default function DecisionBadge({ beslut, large = false }) {
  const v = VARIANTS[beslut] ?? { backgroundColor: colors.card, borderColor: colors.gray030, color: colors.text };
  return (
    <View
      style={[styles.tag, large && styles.large, { backgroundColor: v.backgroundColor, borderColor: v.borderColor }]}
      accessibilityLabel={`Decision ${beslut}`}
    >
      <Text style={[styles.text, large && styles.largeText, { color: v.color }]}>{beslut}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  tag: {
    alignSelf: 'flex-start',
    borderWidth: 1,
    borderRadius: radius.tag,
    paddingHorizontal: space.s080,
  },
  large: { paddingHorizontal: space.s090, paddingVertical: space.s060 },
  text: { fontFamily: font.family, fontSize: font.size090, fontWeight: font.bold, letterSpacing: 0.5, lineHeight: font.size090 * 1.5 },
  largeText: { fontSize: font.size110, lineHeight: font.size110 * 1.25 },
});
