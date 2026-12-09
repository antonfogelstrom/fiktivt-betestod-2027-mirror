// A horizontal bar drawn with a plain View width in percent (no chart library, spec 7.6).
import { StyleSheet, Text, View } from 'react-native';
import { colors, radius, space, text } from '../theme';

export default function Bar({ label, value, max, display, color = colors.primary }) {
  const pct = max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
  return (
    <View style={styles.wrap} accessibilityLabel={`${label}: ${display ?? value}`}>
      <View style={styles.header}>
        <Text style={text.label}>{label}</Text>
        <Text style={text.body}>{display ?? value}</Text>
      </View>
      <View style={styles.track}>
        <View style={[styles.fill, { width: `${pct}%`, backgroundColor: color }]} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: space.s060 },
  header: { flexDirection: 'row', justifyContent: 'space-between', gap: space.s080 },
  track: { height: 14, backgroundColor: colors.gray010, borderRadius: radius.r010, overflow: 'hidden' },
  fill: { height: '100%', borderRadius: radius.r010 },
});
