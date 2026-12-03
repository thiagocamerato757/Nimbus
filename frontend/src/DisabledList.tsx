import { useEffect, useState } from 'react';
import { ApiError, requestSnapshot } from './api';
import { CharacterMultiSelect } from './CharacterMultiSelect';
import { useLiveQuery } from './useLiveQuery';
import { errorText, t } from './i18n';
import type { Profile } from './types';

// The Workspace list only pre-fills new Series; each Series edits its own list
// through Series rule settings, with the impact preview.
export function DisabledList({ profile, onSaved, onLoaded }: {
  profile: Profile; onSaved: () => void; onLoaded: (ids: string[]) => void;
}) {
  const path = `/workspace/disabled/${profile.id}`;
  const query = useLiveQuery<string[]>(path);
  const [edit, setEdit] = useState<{ ids: string[]; version: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const loaded = query.snapshot?.data;
  useEffect(() => { if (loaded) onLoaded(loaded); }, [loaded, onLoaded]);
  const selected = edit?.ids ?? loaded ?? [];
  return <section className="panel" aria-label={t('workspaceDisabled')}>
    <h2>{t('workspaceDisabled')}</h2>
    <p>{t('workspaceDisabledHint')}</p>
    {(error || query.error) && <p role="alert">{errorText(error || query.error)}</p>}
    <form onSubmit={async event => {
      event.preventDefault();
      if (!edit) return;
      setBusy(true); setError('');
      try {
        await requestSnapshot(path, { character_ids: edit.ids }, edit.version);
        setEdit(null); await query.refresh(); onSaved();
      } catch (e) {
        setError(e instanceof ApiError ? e.code : 'unexpected');
        if (e instanceof ApiError && e.code === 'stale_version') {
          setEdit(null); await query.refresh();
        }
      } finally { setBusy(false); }
    }}>
      <CharacterMultiSelect label={t('disabledCharacters')} catalog={profile.catalog} value={selected}
        disabled={busy || !query.snapshot}
        onChange={ids => setEdit({ ids, version: edit?.version ?? query.snapshot!.version })} />
      <button disabled={busy || !edit}>{t('saveDisabled')}</button>
      {edit && <button type="button" disabled={busy} onClick={() => setEdit(null)}>{t('cancelCorrection')}</button>}
    </form>
  </section>;
}
