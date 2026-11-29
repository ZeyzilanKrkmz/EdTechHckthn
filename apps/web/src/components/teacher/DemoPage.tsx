import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import { clearChatSession } from "../../features/chat/chatSession";
import { DEMO_STUDENT_ID } from "../../features/twin/useTwin";
import { resetGuideProgress } from "../../features/universe/guideProgress";
import { Button, ConfirmDialog, PageHeader, StatusMessage, useToast } from "../../ui";
import "./TeacherPages.css";

export function DemoPage() {
  const queryClient = useQueryClient();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const toast = useToast();
  const reset = useMutation({
    mutationFn: () => api.resetDemo(DEMO_STUDENT_ID),
    onSuccess: async () => {
      resetGuideProgress();
      clearChatSession(DEMO_STUDENT_ID);
      setConfirmOpen(false);
      toast.show("success", "Demo başlangıç durumuna döndü.");
      await queryClient.invalidateQueries();
    },
    onError: () => setConfirmOpen(false),
  });

  return (
    <div className="stack">
      <PageHeader id="demo-title" eyebrow="Sunum aracı" title="Demo Ayarları" subtitle="Demo verilerini kontrollü biçimde başlangıç durumuna döndürün." />
      <section className="danger-panel fx-soft fx-tone-danger" aria-labelledby="reset-title">
        <div>
          <p className="danger-panel__eyebrow">Tehlikeli işlem</p>
          <h2 id="reset-title">Ece demosunu sıfırla</h2>
          <p>Öğrenme kanıtları, görev ilerlemesi, bağımsız skor ve gezegen rehberi başlangıç durumuna döner. Bu işlem geri alınamaz.</p>
          <p className="danger-panel__scope">Etkilenir: Ece'nin kanıtları ve skorları. Etkilenmez: öğrenci profili ve içerik önerileri.</p>
        </div>
        <Button variant="destructive" icon="refresh" onClick={() => setConfirmOpen(true)} loading={reset.isPending}>Demoyu sıfırlamayı başlat</Button>
      </section>
      <div aria-live="polite" aria-atomic="true">
        {reset.isError && <StatusMessage kind="error">Sıfırlanamadı. Bağlantıyı kontrol edip tekrar deneyin.</StatusMessage>}
      </div>
      <ConfirmDialog
        open={confirmOpen}
        title="Demo verilerini sıfırlamak istiyor musunuz?"
        description="Ece'nin kanıtları, skorları ve görev ilerlemesi başlangıç değerlerine dönecek. Bu işlem geri alınamaz."
        confirmLabel="Demoyu şimdi sıfırla"
        busy={reset.isPending}
        items={[
          "Ece'nin öğrenme kanıtları silinir",
          "Bağımsız skor başlangıç değerine (35) döner",
          "Görev ve gezegen rehberi ilerlemesi sıfırlanır",
        ]}
        warning="Bu işlem geri alınamaz. Öğrenci profili ve içerik önerileri etkilenmez."
        onCancel={() => setConfirmOpen(false)}
        onConfirm={() => reset.mutate()}
      />
    </div>
  );
}
