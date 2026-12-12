import { create } from "zustand";
import { persist } from "zustand/middleware";

// Dark by default, like the member app; the header button switches to light and the choice is kept.
const systemTheme = () => "dark";

export const useUiStore = create()(
  persist(
    (set) => ({
      theme: systemTheme(),
      sidebarOpen: false,
      // Desktop: the section menu can be folded away; the header then shows a burger to bring it back.
      sidebarCollapsed: false,
      branchId: "",
      toggleTheme: () => set((s) => ({ theme: s.theme === "dark" ? "light" : "dark" })),
      setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
      setSidebarCollapsed: (sidebarCollapsed) => set({ sidebarCollapsed }),
      setBranchId: (branchId) => set({ branchId }),
    }),
    {
      name: "sz_ui",
      partialize: ({ theme, branchId, sidebarCollapsed }) => ({ theme, branchId, sidebarCollapsed }),
    },
  ),
);
