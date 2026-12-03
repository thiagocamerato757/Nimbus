import { useEffect, useState } from 'react';
import { ApiError, request, requestSnapshot } from './api';
import { errorText, t } from './i18n';
import type { LapsedAcknowledgement, Series } from './types';

// After a rules update the server summarizes every Acknowledgement that no longer
// applies, whatever the cause. Corrections were already explained when saved; this
// is a summary the analyst reviews once and dismisses.
export function LapsedAcknowledgements({ series, version, onDismissed }: {
  series: Series[]; version: string; onDismissed: () => void;
}) {
  const [items, setItems] = useState<LapsedAcknowledgement[]>([]);
  const [error, setError] = useState('');
  useEffect(() => { request<LapsedAcknowledgement[]>('/lapsed-acknowledgements').then(setItems, () => setItems([])); }, []);
  if (!items.length) return null;
  const label = (id: string) => {
    const teams = series.find(s => s.id === id)?.teams;
    return teams ? t('vs', { a: teams[0].name, b: teams[1].name }) : id;
  };
  async function dismiss() {
    try {
      await requestSnapshot('/lapsed-acknowledgements/dismiss', {}, version);
      setItems([]); onDismissed();
    } catch (e) { setError(errorText(e instanceof ApiError ? e.code : 'unexpected')); }
  }
  return <section className="panel" role="status" aria-label={t('lapsedTitle')} data-testid="lapsed-acknowledgements">
    <h2>{t('lapsedTitle')}</h2>
    <p>{t('lapsedHint')}</p>
    {error && <p role="alert">{error}</p>}
    <ul>{items.map(item => <li key={`${item.game_id}-${item.turn_index}-${item.rule}`}>
      {t('lapsedItem', { series: label(item.series_id), game: item.game_number, replay: item.replay ? t('lapsedReplay') : '', turn: item.turn_index + 1 })} · {errorText(item.rule)}
      {item.cause && <> · {t(item.cause === 'correction' ? 'lapsedByCorrection' : 'lapsedByRulesUpdate')}</>}
      {' · '}{t(item.reason.category)}{item.reason.note && <> · {item.reason.note}</>}
    </li>)}</ul>
    <button onClick={() => void dismiss()}>{t('dismissLapsed')}</button>
  </section>;
}
