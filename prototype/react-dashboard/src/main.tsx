import {Theme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral/built';
import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import './styles.css';
import Console from './Console';

// Dunkel mit Petrol-Akzent (DESIGN.md): nur Akzent-Tokens überschrieben.
const petrol = {
  '--color-accent': '#4fd0d0',
  '--color-on-accent': '#0b1a1c',
  '--color-accent-muted': '#4fd0d033',
  '--color-text-accent': '#4fd0d0',
  '--color-icon-accent': '#4fd0d0',
  height: '100vh',
} as React.CSSProperties;

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Theme theme={neutralTheme} mode="dark">
        <div style={petrol}>
          <Console />
        </div>
    </Theme>
  </StrictMode>,
);
