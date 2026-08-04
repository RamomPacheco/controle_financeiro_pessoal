import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatMoney } from "@/lib/format";
import type { InstallmentActivity } from "@/lib/types";

export function InstallmentsTable({ data }: { data: InstallmentActivity[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Parcelamentos (vencimento neste mês)</CardTitle>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Nenhuma parcela com vencimento neste mês.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Parcela</TableHead>
                <TableHead>Vencimento</TableHead>
                <TableHead>Valor mês</TableHead>
                <TableHead>Total compra</TableHead>
                <TableHead>Conta</TableHead>
                <TableHead>Categoria</TableHead>
                <TableHead>Descrição</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((p) => (
                <TableRow key={p.grupo_id}>
                  <TableCell>{p.parcela_este_mes}</TableCell>
                  <TableCell>{p.vencimento}</TableCell>
                  <TableCell>{formatMoney(p.valor_este_mes)}</TableCell>
                  <TableCell>{formatMoney(p.total_geral)}</TableCell>
                  <TableCell>{p.conta}</TableCell>
                  <TableCell>{p.categoria}</TableCell>
                  <TableCell>{p.resumo}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
