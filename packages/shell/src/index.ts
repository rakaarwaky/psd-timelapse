/**
 * Shared shell exports (AES surface layer).
 *
 * ShellLayout is the single outer frame for all app pages. HeaderMenu and
 * Footer are re-exported so consumers import everything shell-related from
 * one place (@shell).
 */

export { ShellLayout } from "./surface_shell_layout";
export type { ShellLayoutProps } from "./surface_shell_layout";

// Re-export header surfaces for shell consumers (AES506 orphan compliance:
// header surfaces are imported by root_web_main_entry.ts directly).
export { HeaderMenu, HeaderMenuHero } from "../../header/src/index";
export type {
  HeaderMenuProps,
  NavLink,
  UserProfile,
  HeaderMenuHeroProps,
  HeroCta,
  HeroMetric,
} from "../../header/src/index";

// Re-export footer surfaces for shell consumers (AES506 orphan compliance:
// footer surfaces are imported by root_web_main_entry.ts directly).
export { Footer } from "../../footer/src/index";
export type { FooterProps, FooterLink } from "../../footer/src/index";
