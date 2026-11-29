import type { ProfileMenuItem } from "../../ui";

type Notify = (message: string) => void;

/**
 * The profile menus are real, keyboard-operable controls. "Profilim" opens the portal's profile page;
 * the other pages do not exist in this demo build, so selecting them says so honestly.
 */
export function profileItems(
  kind: "student" | "teacher",
  notify: Notify,
  extra: readonly ProfileMenuItem[] = [],
): readonly ProfileMenuItem[] {
  const soon = (label: string) => () => notify(`${label} demo sürümünde henüz açık değil.`);
  const common: ProfileMenuItem[] = [
    {
      id: "profile",
      label: "Profilim",
      icon: "user",
      onSelect: () => {
        window.location.hash = kind === "student" ? "/ogrenci/profil" : "/ogretmen/profil";
      },
    },
    { id: "settings", label: "Ayarlar", icon: "settings", onSelect: soon("Ayarlar") },
  ];
  const middle: ProfileMenuItem[] =
    kind === "student"
      ? [{ id: "help", label: "Yardım", icon: "help", onSelect: soon("Yardım") }]
      : [{ id: "notify", label: "Bildirim tercihleri", icon: "bell", onSelect: soon("Bildirim tercihleri") }];
  const logout: ProfileMenuItem = {
    id: "logout",
    label: "Çıkış yap",
    icon: "logout",
    danger: true,
    onSelect: () => notify("Oturum yönetimi demo sürümünde yok; çıkış yapılmadı."),
  };
  return [...common, ...middle, ...extra, logout];
}
