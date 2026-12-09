// The reason codes (`koder`) with plain-English explanations from src/reasons.js.
import { StyleSheet, Text, View } from 'react-native';
import { explain } from '../reasons';
import { colors, font, radius, space, text } from '../theme';

export default function ReasonList({ koder }) {
  if (!koder || koder.length === 0) {
    return <Text style={text.body}>No reason codes: the application met every rule.</Text>;
  }
  return (
    <View style={styles.list}>
      {koder.map((kod) => (
        <View key={kod} style={styles.row}>
          <View style={styles.code}>
            <Text style={[text.mono, styles.codeText]}>{kod}</Text>
          </View>
          <Text style={[text.body, styles.explain]}>{explain(kod)}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: space.s080 },
  row: { flexDirection: 'row', alignItems: 'flex-start', gap: space.s080 },
  code: {
    backgroundColor: colors.blueLight,
    borderColor: colors.blueDark,
    borderWidth: 1,
    borderRadius: radius.tag,
    paddingHorizontal: space.s060,
    minWidth: 64,
    alignItems: 'center',
  },
  codeText: { color: colors.blueDark, fontWeight: font.bold, lineHeight: font.size090 * 1.6 },
  explain: { flex: 1 },
});
