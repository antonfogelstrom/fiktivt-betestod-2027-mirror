// An error banner with an optional Retry button.
import { errorMessage } from '../api';
import Banner from './Banner';
import Button from './Button';

export default function ErrorBox({ error, onRetry, title = 'Något gick fel' }) {
  return (
    <Banner
      kind="error"
      title={title}
      action={onRetry ? <Button title="Försök igen" onPress={onRetry} compact /> : null}
    >
      {errorMessage(error)}
    </Banner>
  );
}
