import { zodResolver } from "@hookform/resolvers/zod";
import { Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import { Field, FormError } from "@/components/common/field";
import { FilterBar, PageHeader } from "@/components/common/page";
import { SearchInput } from "@/components/common/search-input";
import { fromApiRanges, WeeklyEditor } from "@/components/common/weekly-editor";
import { DataTable } from "@/components/tables/data-table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/inputs";
import { useBranchId, useCan } from "@/features/auth/hooks";
import { useFilters } from "@/hooks/use-filters";
import { applyApiError } from "@/hooks/use-form-error";
import { api } from "@/lib/api";
import { formatAmount, formatDate, formatMoney, formatPhone, todayIso } from "@/lib/format";
import { EMPLOYMENT_STATUS, SALARY_TYPE } from "@/lib/labels";
import { exceeds, trimZeros } from "@/lib/money";
import { useApi, useApiMutation } from "@/lib/query";
import { zDate, zMoney, zName, zOptionalDate, zOptionalId, zPhone, zText } from "@/lib/zod";

const schema = z
  .object({
    full_name: zName,
    phone: zPhone,
    position: z.string().trim().min(2, "Kamida 2 belgi").max(80, "Ko‘pi bilan 80 belgi"),
    user_id: zOptionalId,
    status: z.enum(["ACTIVE", "ON_LEAVE", "TERMINATED"]),
    salary_type: z.enum(["MONTHLY", "HOURLY", "PER_DAY", "PERCENT"]),
    salary_amount: zMoney,
    hired_on: zDate,
    terminated_on: zOptionalDate,
    notes: zText(2000),
  })
  .refine((v) => (v.status === "TERMINATED") === (v.terminated_on !== null), {
    path: ["terminated_on"],
    message: "Bo‘shagan xodim uchun sana ko‘rsatiladi",
  })
  .refine((v) => v.terminated_on === null || v.terminated_on >= v.hired_on, {
    path: ["terminated_on"],
    message: "Ishga kirgan sanadan oldin bo‘lmasin",
  })
  .refine((v) => v.salary_type !== "PERCENT" || !exceeds(v.salary_amount, "100"), {
    path: ["salary_amount"],
    message: "Foiz 100 dan oshmasin",
  });

function EmployeeForm({ employee, onDone }) {
  const can = useCan();
  const branchId = useBranchId();
  const [shifts, setShifts] = useState(fromApiRanges(employee?.shifts ?? []));
  const users = useApi("/users", { is_active: "true", page_size: 100 }, { enabled: can("users.manage") });
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      full_name: employee?.full_name ?? "",
      phone: employee?.phone ?? "",
      position: employee?.position ?? "",
      user_id: employee?.user_id ?? "",
      status: employee?.status ?? "ACTIVE",
      salary_type: employee?.salary_type ?? "MONTHLY",
      salary_amount: employee ? trimZeros(employee.salary_amount) : "0",
      hired_on: employee?.hired_on ?? todayIso(),
      terminated_on: employee?.terminated_on ?? "",
      notes: employee?.notes ?? "",
    },
  });
  const { errors } = form.formState;
  const status = useWatch({ control: form.control, name: "status" });
  const save = useApiMutation({
    fn: (v) =>
      employee
        ? api.put(`/employees/${employee.id}`, { ...v, shifts })
        : api.post("/employees", { ...v, shifts, branch_id: branchId ?? null }),
    success: "Xodim saqlandi",
    silent: true,
    onSuccess: onDone,
    onError: (e) => applyApiError(e, form.setError, Object.keys(schema.shape)),
  });
  return (
    <form onSubmit={form.handleSubmit((v) => save.mutate(v))} className="grid gap-4 sm:grid-cols-2" noValidate>
      <div className="empty:hidden sm:col-span-2">
        <FormError message={errors.root?.message} />
      </div>
      <Field label="F.I.Sh." error={errors.full_name?.message} required>
        <Input {...form.register("full_name")} />
      </Field>
      <Field label="Telefon" error={errors.phone?.message} required>
        <Input type="tel" {...form.register("phone")} />
      </Field>
      <Field label="Lavozim" error={errors.position?.message} required>
        <Input {...form.register("position")} />
      </Field>
      {users.data && (
        <Field label="Tizim foydalanuvchisi" hint="Huquqlar foydalanuvchi roli orqali beriladi">
          <Select {...form.register("user_id")}>
            <option value="">Biriktirilmagan</option>
            {users.data.items.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name} ({u.username})
              </option>
            ))}
          </Select>
        </Field>
      )}
      <Field label="Ish haqi turi">
        <Select {...form.register("salary_type")}>
          {Object.entries(SALARY_TYPE).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Miqdori" error={errors.salary_amount?.message} required>
        <Input inputMode="decimal" {...form.register("salary_amount")} />
      </Field>
      <Field label="Ishga kirgan sana" error={errors.hired_on?.message} required>
        <Input type="date" {...form.register("hired_on")} />
      </Field>
      <Field label="Holat">
        <Select {...form.register("status")}>
          {Object.entries(EMPLOYMENT_STATUS).map(([v, { label }]) => (
            <option key={v} value={v}>
              {label}
            </option>
          ))}
        </Select>
      </Field>
      {status === "TERMINATED" && (
        <Field label="Bo‘shagan sana" error={errors.terminated_on?.message} required>
          <Input type="date" {...form.register("terminated_on")} />
        </Field>
      )}
      <Field label="Izoh" error={errors.notes?.message} className="sm:col-span-2">
        <Textarea {...form.register("notes")} />
      </Field>
      <div className="sm:col-span-2">
        <WeeklyEditor label="Ish jadvali" value={shifts} onChange={setShifts} />
      </div>
      <div className="flex justify-end sm:col-span-2">
        <Button type="submit" loading={save.isPending}>
          Saqlash
        </Button>
      </div>
    </form>
  );
}

export function EmployeesPage() {
  const branchId = useBranchId();
  const [editing, setEditing] = useState(null);
  const { values, page, set, setPage } = useFilters(["search", "status"]);
  const query = useApi("/employees", { ...values, page, branch_id: branchId });
  const columns = [
    {
      header: "Xodim",
      cell: (e) => (
        <div>
          <span className="font-bold">{e.full_name}</span>
          <p className="text-[13px] text-muted">{e.position}</p>
        </div>
      ),
    },
    { header: "Telefon", secondary: true, cell: (e) => formatPhone(e.phone) },
    {
      header: "Ish haqi",
      secondary: true,
      cell: (e) =>
        `${SALARY_TYPE[e.salary_type]}: ${e.salary_type === "PERCENT" ? `${formatAmount(e.salary_amount)}%` : formatMoney(e.salary_amount)}`,
    },
    { header: "Ishga kirgan", secondary: true, cell: (e) => formatDate(e.hired_on) },
    {
      header: "Holat",
      cell: (e) => <Badge tone={EMPLOYMENT_STATUS[e.status].tone}>{EMPLOYMENT_STATUS[e.status].label}</Badge>,
    },
    {
      header: "Amallar",
      className: "w-12",
      cell: (e) => (
        <Button variant="ghost" size="icon" aria-label={`${e.full_name}: tahrirlash`} onClick={() => setEditing(e)}>
          <Pencil />
        </Button>
      ),
    },
  ];
  return (
    <>
      <PageHeader photo="employees.jpg" position="center 40%"
        title="Xodimlar"
        actions={
          <Button onClick={() => setEditing("new")}>
            <Plus aria-hidden /> Yangi xodim
          </Button>
        }
      />
      <FilterBar>
        <SearchInput value={values.search} onChange={(v) => set("search", v)} placeholder="Ism, telefon yoki lavozim" />
        <Select aria-label="Holat" value={values.status} onChange={(e) => set("status", e.target.value)}>
          <option value="">Barcha holatlar</option>
          {Object.entries(EMPLOYMENT_STATUS).map(([v, { label }]) => (
            <option key={v} value={v}>
              {label}
            </option>
          ))}
        </Select>
      </FilterBar>
      <Card>
        <DataTable
          label="Xodimlar"
          query={query}
          columns={columns}
          rowKey={(e) => e.id}
          empty="Xodim yo‘q"
          onPage={setPage}
        />
      </Card>
      <Dialog open={editing !== null} onOpenChange={(o) => !o && setEditing(null)} title="Xodim" wide>
        {editing && <EmployeeForm employee={editing === "new" ? undefined : editing} onDone={() => setEditing(null)} />}
      </Dialog>
    </>
  );
}
