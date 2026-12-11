import {Theme} from '@astryxdesign/core/theme';
import {StrictMode, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './styles.css';
import Console from './Console';
import {metaBusinessTheme} from './meta-business';

type Mode = 'light' | 'dark';

function App() {
  const [mode, setMode] = useState<Mode>('light');
  return (
    <Theme theme={metaBusinessTheme} mode={mode}>
      <Console mode={mode} onModeChange={setMode} />
    </Theme>
  );
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
