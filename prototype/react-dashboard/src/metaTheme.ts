import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

// Clean-Business-Look in Meta-Anmutung: kühles Grau als Fläche, weiße Panels,
// Meta-Blau als einziger Akzent, ruhige Rahmen, 8px-Radien, System-Schrift.
// Tupel = [hell, dunkel].
export const metaTheme = defineTheme({
  name: 'meta-business',
  extends: neutralTheme,
  typography: {
    scale: {base: 15, ratio: 1.15},
    body: {
      family: 'system-ui',
      fallbacks: '-apple-system, "Segoe UI", Helvetica, Arial, sans-serif',
    },
    heading: {
      family: 'system-ui',
      fallbacks: '-apple-system, "Segoe UI", Helvetica, Arial, sans-serif',
      weight: '700',
    },
  },
  radius: {base: 8, multiplier: 1},
  tokens: {
    '--color-accent': ['#0866ff', '#2d88ff'],
    '--color-on-accent': ['#ffffff', '#ffffff'],
    '--color-accent-muted': ['#e7f3ff', '#263951'],
    '--color-text-accent': ['#0866ff', '#5aa7ff'],
    '--color-icon-accent': ['#0866ff', '#2d88ff'],
    '--color-background-body': ['#f0f2f5', '#18191a'],
    '--color-background-surface': ['#ffffff', '#242526'],
    '--color-background-card': ['#ffffff', '#242526'],
    '--color-background-muted': ['#f7f8fa', '#2a2b2d'],
    '--color-border': ['#dadde1', '#3e4042'],
    '--color-border-control': ['#ced0d4', '#4e4f50'],
  },
});

export const colorModes = ['light', 'dark'];
