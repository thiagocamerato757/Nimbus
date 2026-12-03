import type { Character } from './types';

// The one Disabled-List picker: Retired Characters are offered only while selected.
export function CharacterMultiSelect({ label, catalog, value, disabled, onChange }: {
  label: string; catalog: Character[]; value: string[]; disabled?: boolean; onChange: (ids: string[]) => void;
}) {
  return <label>{label}<select multiple size={6} disabled={disabled} value={value}
    onChange={event => onChange(Array.from(event.target.selectedOptions, option => option.value))}>
    {catalog.filter(c => !c.retired || value.includes(c.id)).map(c =>
      <option key={c.id} value={c.id}>{c.name}</option>)}
  </select></label>;
}
