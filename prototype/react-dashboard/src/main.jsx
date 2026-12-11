import {Theme} from '@astryxdesign/core/theme';
import {butterTheme} from '@astryxdesign/theme-butter/built';
import {chocolateTheme} from '@astryxdesign/theme-chocolate/built';
import {gothicTheme} from '@astryxdesign/theme-gothic/built';
import {matchaTheme} from '@astryxdesign/theme-matcha/built';
import {neutralTheme} from '@astryxdesign/theme-neutral/built';
import {stoneTheme} from '@astryxdesign/theme-stone/built';
import {y2kTheme} from '@astryxdesign/theme-y2k/built';
import {StrictMode, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './styles.css';
import {App} from './App.jsx';

const THEMES = {
  neutral: neutralTheme, butter: butterTheme, chocolate: chocolateTheme, matcha: matchaTheme,
  stone: stoneTheme, gothic: gothicTheme, y2k: y2kTheme,
};

function Root() {
  const [name, setName] = useState(new URLSearchParams(location.search).get('theme') || 'neutral');
  return (
    <Theme theme={THEMES[name] ?? neutralTheme}>
      <div style={{padding: '8px 24px', borderBottom: '1px solid #8884'}}>
        <label>Theme:{' '}
          <select value={name} onChange={e => setName(e.target.value)}>
            {Object.keys(THEMES).map(t => <option key={t}>{t}</option>)}
          </select>
        </label>
      </div>
      <App />
    </Theme>
  );
}

createRoot(document.getElementById('root')).render(<StrictMode><Root /></StrictMode>);
