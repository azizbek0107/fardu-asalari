import { Plus } from "lucide-react";
import { useState } from "react";
import { Field } from "@/components/common/field";
import { LoadingRows } from "@/components/common/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Checkbox, Input } from "@/components/ui/inputs";
import { useMe } from "@/features/auth/hooks";
import { api } from "@/lib/api";
import { useApi, useApiMutation } from "@/lib/query";

function RoleForm({ role, onDone }) {
  const { data: permissions } = useApi("/permissions");
  const { data: me } = useMe();
  const [name, setName] = useState(role?.name ?? "");
  const [code, setCode] = useState(role?.code ?? "");
  const [selected, setSelected] = useState(() => new Set(role?.permissions.map((p) => p.code)));
  const locked = role?.code === "SUPER_ADMIN";
  const body = { name: name.trim(), permissions: [...selected] };
  const save = useApiMutation({
    fn: () =>
      role ? api.patch(`/roles/${role.id}`, body) : api.post("/roles", { ...body, code: code.trim().toUpperCase() }),
    success: "Rol saqlandi",
    onSuccess: onDone,
  });
  const remove = useApiMutation({
    fn: () => api.delete(`/roles/${role?.id}`),
    success: "Rol o‘chirildi",
    onSuccess: onDone,
  });
  const toggle = (value, on) =>
    setSelected((old) => {
      const next = new Set(old);
      if (on) next.add(value);
      else next.delete(value);
      return next;
    });
  const valid = name.trim().length >= 2 && (role || /^[A-Z][A-Z0-9_]{2,39}$/.test(code.trim().toUpperCase()));
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Nomi" required>
          <Input value={name} onChange={(e) => setName(e.target.value)} maxLength={80} disabled={locked} />
        </Field>
        <Field label="Kodi" hint="Lotin harflari, masalan GUARD" required>
          <Input value={code} onChange={(e) => setCode(e.target.value)} maxLength={40} disabled={!!role} />
        </Field>
      </div>
      <fieldset disabled={locked}>
        <legend className="mb-2 text-[13px] font-semibold">Ruxsatlar</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {permissions?.map((p) => (
            <Checkbox
              key={p.code}
              label={p.label}
              checked={selected.has(p.code)}
              disabled={!me?.permissions.includes(p.code)}
              onChange={(e) => toggle(p.code, e.target.checked)}
            />
          ))}
        </div>
      </fieldset>
      {!locked && (
        <div className="flex justify-between">
          {role && !role.is_system ? (
            <Button variant="ghost" className="text-danger" onClick={() => remove.mutate()} loading={remove.isPending}>
              Rolni o‘chirish
            </Button>
          ) : (
            <span />
          )}
          <Button onClick={() => save.mutate()} loading={save.isPending} disabled={!valid}>
            Saqlash
          </Button>
        </div>
      )}
    </div>
  );
}

export function RolesPanel() {
  const { data } = useApi("/roles");
  const [editing, setEditing] = useState(null);
  if (!data) return <LoadingRows />;
  return (
    <>
      <div className="mb-3 flex justify-end">
        <Button onClick={() => setEditing("new")}>
          <Plus aria-hidden /> Yangi rol
        </Button>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {data.map((r) => (
          <Card key={r.id}>
            <CardBody>
              <div className="flex justify-between gap-2">
                <h2 className="font-bold">{r.name}</h2>
                {r.is_system && <Badge>Tizim</Badge>}
              </div>
              <p className="text-muted">{r.permissions.length} ta ruxsat</p>
              <Button className="mt-3" size="sm" variant="outline" onClick={() => setEditing(r)}>
                Ko‘rish
              </Button>
            </CardBody>
          </Card>
        ))}
      </div>
      <Dialog open={editing !== null} onOpenChange={(o) => !o && setEditing(null)} title="Rol" wide>
        {editing && <RoleForm role={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />}
      </Dialog>
    </>
  );
}
