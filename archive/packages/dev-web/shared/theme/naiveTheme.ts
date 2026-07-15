/**
 * Tujuan: Overriding tema global untuk komponen library Naive UI.
 * Masalah: Library pihak ketiga harus sesuai dengan identitas visual dan sistem desain kustom aplikasi.
 * Solusi: Pemetaan token desain TOKENS ke dalam konfigurasi themeOverrides yang digunakan oleh n-config-provider.
 */
import type { GlobalThemeOverrides } from 'naive-ui';
import { TOKENS } from './themeTokens';

export const themeOverrides: GlobalThemeOverrides = {
  common: {
    bodyColor: TOKENS.canvas.base,
    cardColor: TOKENS.canvas.surface,
    modalColor: TOKENS.canvas.surface,
    popoverColor: TOKENS.canvas.surface,
    tableColor: TOKENS.canvas.surface,
    inputColor: TOKENS.canvas.elevated,
    textColorBase: TOKENS.content.primary,
    textColor1: TOKENS.content.primary,
    textColor2: TOKENS.content.secondary,
    textColor3: TOKENS.content.muted,
    borderColor: TOKENS.border.default,
    dividerColor: TOKENS.border.default,
    primaryColor: TOKENS.status.info,
    primaryColorHover: '#60a5fa',
    primaryColorPressed: '#2563eb',
    successColor: TOKENS.status.success,
    warningColor: TOKENS.status.warning,
    errorColor: TOKENS.status.danger,
  },
  Card: {
    color: TOKENS.canvas.surface, colorEmbedded: TOKENS.canvas.surface,
    borderColor: TOKENS.border.default, titleTextColor: TOKENS.content.primary,
    textColor: TOKENS.content.secondary,
  },
  Timeline: {
    titleTextColor: TOKENS.content.primary, contentTextColor: TOKENS.content.secondary,
    metaTextColor: TOKENS.content.muted,
  },
  Menu: {
    color: 'transparent', itemColorActive: TOKENS.canvas.elevated,
    itemColorHover: TOKENS.canvas.elevated, itemTextColor: TOKENS.content.secondary,
    itemTextColorActive: TOKENS.content.primary, itemTextColorHover: TOKENS.content.primary,
  },
  Button: { textColor: TOKENS.content.primary },
  Input: {
    color: TOKENS.canvas.elevated, colorFocus: TOKENS.canvas.elevated,
    textColor: TOKENS.content.primary, placeholderColor: TOKENS.content.muted,
    borderColor: TOKENS.border.default,
  },
  DataTable: {
    thColor: TOKENS.canvas.elevated, tdColor: TOKENS.canvas.surface,
    thTextColor: TOKENS.content.primary, tdTextColor: TOKENS.content.secondary,
    borderColor: TOKENS.border.default,
  },
};
