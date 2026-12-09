// A glass card with an optional heading.
import { StyleSheet, Text, View } from 'react-native';
import { card, space, text } from '../theme';

export default function Section({ title, children, style }) {
  return (
    <View style={[styles.card, style]}>
      {title ? <Text style={text.h3} accessibilityRole="header">{title}</Text> : null}
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: { ...card, gap: space.s100 },
});
