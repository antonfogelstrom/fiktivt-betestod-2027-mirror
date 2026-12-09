// A labelled text input on a dark glass background, with an error message under it when `error` is set.
import { useState } from 'react';
import { StyleSheet, Text, TextInput, View } from 'react-native';
import { colors, focusRing, font, radius, space, text } from '../theme';

export default function Field({ label, hint, value, onChangeText, error, keyboardType, placeholder, width }) {
  const [focused, setFocused] = useState(false);
  return (
    <View style={[styles.field, width && { width }]}>
      <Text style={text.label}>{label}</Text>
      {hint ? <Text style={[text.small, styles.hint]}>{hint}</Text> : null}
      <TextInput
        accessibilityLabel={label}
        value={value}
        onChangeText={onChangeText}
        keyboardType={keyboardType}
        placeholder={placeholder}
        placeholderTextColor={colors.gray050}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        style={[styles.input, error && styles.inputError, focused && focusRing]}
      />
      {error ? <Text style={[text.small, styles.error]}>{error}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  field: { gap: space.s060, flexGrow: 1, flexBasis: 200 },
  hint: { color: colors.gray060 },
  input: {
    fontFamily: font.family,
    fontSize: font.size100,
    color: colors.text,
    backgroundColor: colors.inputBg,
    borderWidth: 1,
    borderColor: colors.gray050,
    borderRadius: radius.r010,
    paddingVertical: space.s070,
    paddingHorizontal: space.s080,
  },
  inputError: { borderColor: colors.redDark, borderWidth: 2 },
  error: { color: colors.redDark, fontWeight: font.demibold },
});
