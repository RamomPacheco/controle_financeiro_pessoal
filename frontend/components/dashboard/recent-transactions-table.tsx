import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatMoney } from "@/lib/format";
import type { Transaction } from "@/lib/types";

export function RecentTransactionsTable({ data }: { data: Transaction[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Últimas transações</CardTitle>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Sem transações.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Data</TableHead>
                <TableHead>Conta</TableHead>
                <TableHead>Categoria</TableHead>
                <TableHead>Tipo</TableHead>
                <TableHead>Parcela</TableHead>
                <TableHead>Valor</TableHead>
                <TableHead>Descrição</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((t) => (
                <TableRow key={t.id}>
                  <TableCell>{t.occurred_on}</TableCell>
                  <TableCell>{t.account_name}</TableCell>
                  <TableCell>{t.category_name ?? ""}</TableCell>
                  <TableCell>
                    <Badge variant={t.kind === "income" ? "default" : "destructive"}>
                      {t.kind === "income" ? "Receita" : "Despesa"}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    {t.installment_n && t.installment_of ? `${t.installment_n}/${t.installment_of}` : ""}
                  </TableCell>
                  <TableCell>{formatMoney(t.amount)}</TableCell>
                  <TableCell>{(t.description ?? "").split("[Parcela")[0].trim()}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
