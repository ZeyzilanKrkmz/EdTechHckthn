import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import { Button, Card, PageHeader, StatusMessage } from "../../ui";

export function DemoPage() {
  const queryClient = useQueryClient();
  const reset = useMutation({
    mutationFn: () => api.resetDemo(),
    onSuccess: () => queryClient.invalidateQueries(),
  });
  return (
    <div className="stack">
      <PageHeader
        id="demo-title"
        eyebrow="Sunum aracı"
        title="Demo Ayarları"
        subtitle="Ece'nin verilerini ve öğrenme kanıtlarını başlangıç durumuna döndürür."
      />
      <Card>
        <Button icon="refresh" onClick={() => reset.mutate()} disabled={reset.isPending}>
          {reset.isPending ? "Sıfırlanıyor..." : "Demoyu sıfırla"}
        </Button>
        {reset.isSuccess && (
          <p className="demo-msg">
            <StatusMessage kind="success">Demo başlangıç durumuna döndü.</StatusMessage>
          </p>
        )}
        {reset.isError && (
          <p className="demo-msg">
            <StatusMessage kind="error">Sıfırlanamadı, tekrar dene.</StatusMessage>
          </p>
        )}
      </Card>
    </div>
  );
}
