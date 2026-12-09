// A two-column table with thin row rules and faint striping.
import { StyleSheet, Text, View } from 'react-native';
import { colors, font, space, text } from '../theme';

export default function KeyValueTable({ rows }) {
  return (
    <View style={styles.table}>
      {rows.map(([label, value], i) => (
        <View key={`${i}-${label}`} style={[styles.row, i % 2 === 1 && styles.striped]}>
          <Text style={[text.small, styles.label]}>{label}</Text>
          <Text style={[text.body, styles.value]}>{value}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  table: { borderTopWidth: 1, borderTopColor: colors.brownAccent },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: space.s100,
    paddingVertical: space.s060,
    paddingHorizontal: space.s080,
    borderBottomWidth: 1,
    borderBottomColor: colors.brownMid,
  },
  striped: { backgroundColor: colors.striped },
  label: { flex: 1, fontWeight: font.bold },
  value: { textAlign: 'right', fontVariant: ['tabular-nums'] },
});
