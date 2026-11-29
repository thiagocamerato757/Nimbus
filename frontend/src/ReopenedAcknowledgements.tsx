import { useEffect, useState } from 'react';
import { ApiError, request, requestSnapshot } from './api';
import { errorText, t } from './i18n';
import type { ReopenedAcknowledgement } from './types';

// A rules update reopens Acknowledgements that stop matching their causes. The
// server lists each one once; the analyst reviews the list and dismisses it.
export function ReopenedAcknowledgements({ version, onDismissed }: { version: string; onDismissed: () => void }) {
  const [items, setItems] = useState<ReopenedAcknowledgement[]>([]);
  const [error, setError] = useState('');
  useEffect(() => { request<ReopenedAcknowledgement[]>('/reopened-acknowledgements').then(setItems, () => setItems([])); }, []);
  if (!items.length) return null;
  async function dismiss() {
    try {
      await requestSnapshot('/reopened-acknowledgements/dismiss', {}, version);
      setItems([]); onDismissed();
    } catch (e) { setError(errorText(e instanceof ApiError ? e.code : 'unexpected')); }
  }
  return <section className="panel" role="status" aria-label={t('reopenedTitle')} data-testid="reopened-acknowledgements">
    <h2>{t('reopenedTitle')}</h2>
    <p>{t('reopenedHint')}</p>
    {error && <p role="alert">{error}</p>}
    <ul>{items.map(item => <li key={`${item.game_id}-${item.turn_index}-${item.rule}`}>
      {t('reopenedItem', { series: item.series_label, game: item.game_number, turn: item.turn_index + 1 })} · {errorText(item.rule)} · {t(item.reason.category)}{item.reason.note && <> · {item.reason.note}</>}
    </li>)}</ul>
    <button onClick={() => void dismiss()}>{t('dismissReopened')}</button>
  </section>;
}
