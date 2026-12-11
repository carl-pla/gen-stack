import {Theme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral/built';
import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import './styles.css';
import {App} from './App.jsx';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <Theme theme={neutralTheme}>
      <App />
    </Theme>
  </StrictMode>,
);
