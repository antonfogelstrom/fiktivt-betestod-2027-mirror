// A banner: notis (blue), success (green), warning (amber), error (red), as a tint with a bright left edge.
import { StyleSheet, Text, View } from 'react-native';
import { colors, font, radius, space, text } from '../theme';

const KINDS = {
  notis: { backgroundColor: colors.blueLight, borderColor: colors.blueDark },
  success: { backgroundColor: colors.greenLight, borderColor: colors.ok },
  warning: { backgroundColor: colors.orangeLight, borderColor: colors.orangeDark },
  error: { backgroundColor: colors.redLight, borderColor: colors.redDark },
};

export default function Banner({ kind = 'notis', title, children, action }) {
  const k = KINDS[kind];
  return (
    <View style={[styles.banner, k]} accessibilityRole={kind === 'error' ? 'alert' : undefined}>
      <View style={styles.body}>
        {title ? <Text style={[text.body, styles.title]}>{title}</Text> : null}
        {typeof children === 'string' ? <Text style={text.body}>{children}</Text> : children}
      </View>
      {action}
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    borderLeftWidth: 4,
    borderRadius: radius.r015,
    padding: space.s100,
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: space.s090,
  },
  body: { flex: 1, minWidth: 200, gap: space.s060 },
  title: { fontWeight: font.bold },
});
