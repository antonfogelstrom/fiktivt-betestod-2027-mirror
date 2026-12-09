import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

// Must be written exactly like this so Expo inlines it at build time.
// render.yaml sets it for the deployed site; locally we call the dev API.
const API_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

export default function App() {
  const [state, setState] = useState({ status: 'loading' });

  useEffect(() => {
    // GET /hello -> HelloResponse, see fiktivt-betestod-2027-openapi/openapi.yaml
    fetch(`${API_URL}/hello`)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((body) => setState({ status: 'ok', message: body.message }))
      .catch((error) => setState({ status: 'error', error: String(error) }));
  }, []);

  return (
    <View style={styles.container}>
      {state.status === 'loading' && (
        <Text style={styles.info}>
          Contacting the API… (a sleeping free-tier API can take about a minute to wake up)
        </Text>
      )}
      {state.status === 'ok' && <Text style={styles.message}>{state.message}</Text>}
      {state.status === 'error' && (
        <Text style={styles.error}>Could not reach the API: {state.error}</Text>
      )}
      <Text style={styles.apiUrl}>API: {API_URL}</Text>
      <StatusBar style="auto" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
    gap: 16,
  },
  message: {
    fontSize: 40,
    fontWeight: '700',
  },
  info: {
    fontSize: 16,
    textAlign: 'center',
  },
  error: {
    fontSize: 16,
    color: '#b00020',
    textAlign: 'center',
  },
  apiUrl: {
    fontSize: 12,
    color: '#666',
  },
});
