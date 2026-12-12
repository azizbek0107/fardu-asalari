import { RouterProvider } from "react-router";
import { Providers } from "@/app/providers/providers";
import { router } from "@/app/router/router";

export const App = () => (
  <Providers>
    <RouterProvider router={router} />
  </Providers>
);
