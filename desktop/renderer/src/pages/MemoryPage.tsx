import React, { useEffect, useState } from 'react';
import { Database, Trash2, Search, Plus } from 'lucide-react';
import { novaAPI } from '../lib/api';
import styles from './MemoryPage.module.css';

interface MemoryEntry { key: string; value: string; updated_at: string; }

const CATS = ['preference', 'project_alias', 'app_alias', 'folder_alias'];
const CAT_LABELS: Record<string, string> = {
  preference: 'Preferences',
  project_alias: 'Projects',
  app_alias: 'Applications',
  folder_alias: 'Directories',
};

export default function MemoryPage() {
  const [memory, setMemory] = useState<Record<string, MemoryEntry[]>>({});
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { setMemory(await novaAPI.getMemory()); } catch {}
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const forget = async (cat: string, key: string) => {
    await novaAPI.forgetMemory(cat, key);
    load();
  };

  const filtered = (entries: MemoryEntry[]) =>
    search ? entries.filter(e => e.key.includes(search) || e.value.includes(search)) : entries;

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <h1 className={styles.title}><Database size={22} /> Memory</h1>
        <div className={styles.searchBox}>
          <Search size={14} />
          <input placeholder="Search memory…" value={search} onChange={e => setSearch(e.target.value)} className={styles.searchInput} />
        </div>
      </div>

      {loading ? (
        <div className={styles.loading}>Loading memory…</div>
      ) : (
        <div className={styles.categories}>
          {CATS.map(cat => {
            const entries = filtered(memory[cat] ?? []);
            return (
              <div key={cat} className={styles.catSection}>
                <h3 className={styles.catTitle}>
                  {CAT_LABELS[cat]}
                  <span className={styles.catCount}>{entries.length}</span>
                </h3>
                {entries.length === 0 ? (
                  <p className={styles.empty}>Nothing stored.</p>
                ) : (
                  <div className={styles.entryList}>
                    {entries.map(e => (
                      <div key={e.key} className={styles.entry}>
                        <div className={styles.entryMain}>
                          <span className={styles.entryKey}>{e.key}</span>
                          <span className={styles.entryValue}>{e.value}</span>
                        </div>
                        <button className={styles.forgetBtn} onClick={() => forget(cat, e.key)} title="Forget">
                          <Trash2 size={12} />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
