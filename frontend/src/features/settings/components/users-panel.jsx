import { zodResolver } from "@hookform/resolvers/zod";
import { KeyRound, Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { SearchInput } from "@/components/common/search-input";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input, Select } from "@/components/ui/inputs";
import { useBranches, useMe } from "@/features/auth/hooks";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { useApi, useApiMutation } from "@/lib/query";
import { zName, zOptionalEmail, zOptionalId, zOptionalPhone, zPassword } from "@/lib/zod";

const base = z.object({
  full_name: zName,
  phone: zOptionalPhone,
  email: zOptionalEmail,
  branch_id: zOptionalId,
  role_ids: z.array(z.string()).min(1, "Kamida bitta rol tanlang"),
  is_active: z.boolean(),
});

const createSchema = base.extend({
  username: z
    .string()
    .trim()
    .toLowerCase()
    .regex(/^[a-z0-9._-]{3,50}$/, "3–50 belgi: lotin harflari, raqam, nuqta, chiziqcha"),
  password: zPassword,
});

// The edit form does not show login and password, so they are not validated there.
const editSchema = base.extend({ username: z.string(), password: z.string() });

function UserForm({ user, onDone }) {
  const { data: me } = useMe();
  const { data: roles } = useApi("/roles");
  const { data: branches } = useBranches();
  const isSelf = user?.id === me?.id;
  const form = useForm({
    resolver: zodResolver(user ? editSchema : createSchema),
    defaultValues: {
      username: user?.username ?? "",
      password: "",
      full_name: user?.full_name ?? "",
      phone: user?.phone ?? "",
      email: user?.email ?? "",
      branch_id: user?.branch_id ?? me?.branch_id ?? "",
      role_ids: user?.roles.map((r) => r.id) ?? [],
      is_active: user?.is_active ?? true,
    },
  });
  const { errors } = form.formState;
  const save = useApiMutation({
    fn: ({ username, password, is_active, role_ids, branch_id, ...v }) => {
      if (!user) return api.post("/users", { ...v, username, password, role_ids, branch_id });
      return api.patch(`/users/${user.id}`, isSelf ? v : { ...v, is_active, role_ids, branch_id });
    },
    success: "Foydalanuvchi saqlandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(createSchema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      {!user && (
        <>
          <Field label="Login" error={errors.username?.message} required>
            <Input autoComplete="off" {...form.register("username")} />
          </Field>
          <Field
            label="Vaqtinchalik parol"
            error={errors.password?.message}
            hint="Birinchi kirishda almashtiriladi"
            required
          >
            <Input type="password" autoComplete="new-password" {...form.register("password")} />
          </Field>
        </>
      )}
      <Field label="F.I.Sh." error={errors.full_name?.message} required>
        <Input {...form.register("full_name")} />
      </Field>
      <Field label="Telefon" error={errors.phone?.message}>
        <Input type="tel" {...form.register("phone")} />
      </Field>
      <Field label="Email" error={errors.email?.message}>
        <Input type="email" {...form.register("email")} />
      </Field>
      {!isSelf && (
        <>
          <Field label="Paseka" hint="Tanlansa, faqat shu paseka ko‘rinadi">
            <Select {...form.register("branch_id")} disabled={!!me?.branch_id}>
              <option value="">Barcha pasekalar</option>
              {branches?.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                </option>
              ))}
            </Select>
          </Field>
          <fieldset className="sm:col-span-2">
            <legend className="mb-1.5 text-[13px] font-semibold">Rollar</legend>
            <div className="grid gap-2 sm:grid-cols-3">
              {roles?.map((r) => (
                <Checkbox key={r.id} label={r.name} value={r.id} {...form.register("role_ids")} />
              ))}
            </div>
            {errors.role_ids && (
              <p role="alert" className="mt-1 text-[13px] text-danger">
                {errors.role_ids.message}
              </p>
            )}
          </fieldset>
        </>
      )}
      <div className="flex items-center justify-between sm:col-span-2">
        {user && !isSelf ? <Checkbox label="Faol" {...form.register("is_active")} /> : <span />}
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}

function ResetLink({ token }) {
  // The token sits in the fragment, so it never reaches server logs.
  const link = `${window.location.origin}/reset-password#${token}`;
  const copy = () =>
    navigator.clipboard.writeText(link).then(
      () => toast.success("Havola nusxalandi"),
      () => toast.error("Nusxalab bo‘lmadi"),
    );
  return (
    <div className="space-y-3">
      <p>Havolani xodimga shaxsan bering. U bir marta ishlaydi va 1 soatdan keyin kuyadi.</p>
      <Input readOnly value={link} aria-label="Tiklash havolasi" onFocus={(e) => e.target.select()} />
      <Button onClick={() => void copy()}>Nusxalash</Button>
    </div>
  );
}

export function UsersPanel() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [token, setToken] = useState(null);
  const query = useApi("/users", { search, page });
  const reset = useApiMutation({
    fn: (u) => api.post(`/users/${u.id}/password-reset`),
    onSuccess: (r) => setToken(r.token),
  });
  const columns = [
    {
      header: "Foydalanuvchi",
      cell: (u) => (
        <div>
          <span className="font-bold">{u.full_name}</span>
          <p className="text-[13px] text-muted">{u.username}</p>
        </div>
      ),
    },
    { header: "Rollar", cell: (u) => u.roles.map((r) => r.name).join(", ") },
    { header: "Oxirgi kirish", secondary: true, cell: (u) => formatDateTime(u.last_login_at) },
    {
      header: "Holat",
      cell: (u) => <Badge tone={u.is_active ? "success" : "neutral"}>{u.is_active ? "Faol" : "O‘chirilgan"}</Badge>,
    },
    {
      header: "Amallar",
      className: "w-24",
      cell: (u) => (
        <div className="flex">
          <Button variant="ghost" size="icon" aria-label={`${u.full_name}: tahrirlash`} onClick={() => setEditing(u)}>
            <Pencil />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            aria-label={`${u.full_name}: parolni tiklash`}
            onClick={() => reset.mutate(u)}
            disabled={reset.isPending}
          >
            <KeyRound />
          </Button>
        </div>
      ),
    },
  ];
  return (
    <Card>
      <div className="flex flex-wrap justify-between gap-2 border-b border-border p-3">
        <SearchInput
          value={search}
          onChange={(v) => {
            setSearch(v);
            setPage(1);
          }}
          placeholder="Ism yoki login"
        />
        <Button onClick={() => setEditing("new")}>
          <Plus aria-hidden /> Yangi foydalanuvchi
        </Button>
      </div>
      <DataTable
        label="Foydalanuvchilar"
        query={query}
        columns={columns}
        rowKey={(u) => u.id}
        empty="Topilmadi"
        onPage={setPage}
      />
      <Dialog open={editing !== null} onOpenChange={(o) => !o && setEditing(null)} title="Foydalanuvchi" wide>
        {editing && <UserForm user={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />}
      </Dialog>
      <Dialog open={!!token} onOpenChange={(o) => !o && setToken(null)} title="Parolni tiklash">
        {token && <ResetLink token={token} />}
      </Dialog>
    </Card>
  );
}
