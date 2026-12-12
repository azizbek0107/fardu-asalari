import { ErrorState, LoadingRows } from "@/components/common/states";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { formatDateTime, formatMoney, formatPhone, formatQuantity } from "@/lib/format";
import { PURPOSE, unitLabel } from "@/lib/labels";
import { isPositive } from "@/lib/money";
import { useApi } from "@/lib/query";

const Line = ({ label, value }) =>
  value ? (
    <div className="flex justify-between gap-4">
      <dt>{label}</dt>
      <dd className="text-right font-semibold">{value}</dd>
    </div>
  ) : null;

export function ReceiptDialog({ paymentId, onClose }) {
  const { data, error } = useApi(`/payments/${paymentId}/receipt`, {}, { enabled: !!paymentId });
  return (
    <Dialog open={!!paymentId} onOpenChange={(o) => !o && onClose()} title="Chek">
      {error && <ErrorState message={error.message} />}
      {!data && !error && <LoadingRows rows={3} />}
      {data && data.payment.id === paymentId && (
        <>
          <div className="print-area mx-auto max-w-xs bg-white p-4 text-black">
            <div className="mb-3 border-b border-dashed border-black/40 pb-3 text-center">
              <p className="font-display text-2xl font-bold">{data.farm_name}</p>
              <p>{data.branch_name}</p>
              {data.farm_address && <p>{data.farm_address}</p>}
              {data.farm_phone && <p>{formatPhone(data.farm_phone)}</p>}
            </div>
            <dl className="space-y-1">
              <Line label="Chek" value={`№ ${data.payment.receipt_no}`} />
              <Line label="Vaqt" value={formatDateTime(data.payment.paid_at)} />
              <Line label="Mijoz" value={data.payment.customer_name} />
              <Line label="Mijoz kodi" value={data.payment.customer_code} />
              <Line
                label={PURPOSE[data.payment.purpose]}
                value={data.sale ? `№ ${data.sale.sale_no}` : data.payment.note || "—"}
              />
              <Line label="Usul" value={data.payment.method_name} />
              <Line label="Kassir" value={data.payment.cashier_name} />
            </dl>
            {data.sale && (
              <table className="mt-3 w-full border-t border-dashed border-black/40 pt-2 text-sm">
                <tbody>
                  {data.sale.items.map((i) => (
                    <tr key={i.product_id}>
                      <td className="pt-1">
                        {i.product_name}
                        <br />
                        {formatQuantity(i.quantity)} {unitLabel(i.unit)} × {formatMoney(i.unit_price)}
                      </td>
                      <td className="pt-1 text-right align-bottom">{formatMoney(i.line_total)}</td>
                    </tr>
                  ))}
                  {isPositive(data.sale.discount) && (
                    <tr>
                      <td>Chegirma</td>
                      <td className="text-right">−{formatMoney(data.sale.discount)}</td>
                    </tr>
                  )}
                  <tr className="font-semibold">
                    <td>Jami</td>
                    <td className="text-right">{formatMoney(data.sale.total)}</td>
                  </tr>
                </tbody>
              </table>
            )}
            <div className="mt-3 flex justify-between border-t border-dashed border-black/40 pt-3 text-lg font-bold">
              <span>{data.payment.kind === "REFUND" ? "Qaytarildi" : "To‘landi"}</span>
              <span>{formatMoney(data.payment.amount)}</span>
            </div>
            {data.sale && isPositive(data.sale.balance) && (
              <p className="mt-1 text-right">Qoldiq qarz: {formatMoney(data.sale.balance)}</p>
            )}
            {data.footer && <p className="mt-3 text-center">{data.footer}</p>}
          </div>
          <div className="mt-4 flex justify-end">
            <Button onClick={() => window.print()}>Chop etish</Button>
          </div>
        </>
      )}
    </Dialog>
  );
}
