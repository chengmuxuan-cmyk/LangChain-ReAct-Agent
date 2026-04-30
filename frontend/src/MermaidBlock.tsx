import { useEffect, useMemo, useState } from "react";

type MermaidBlockProps = {
  code: string;
};

let initialized = false;

export default function MermaidBlock({ code }: MermaidBlockProps) {
  const [svg, setSvg] = useState<string>("");
  const [error, setError] = useState<string>("");
  const id = useMemo(() => `mermaid-${Math.random().toString(36).slice(2)}`, []);

  useEffect(() => {
    let active = true;
    setError("");
    setSvg("");
    void import("mermaid")
      .then((mod) => {
        const mermaid = mod.default;
        if (!initialized) {
          mermaid.initialize({
            startOnLoad: false,
            securityLevel: "strict",
            theme: "default",
          });
          initialized = true;
        }
        return mermaid.render(id, code);
      })
      .then((result) => {
        if (!active || !result) return;
        setSvg(result.svg);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(String(err));
      });

    return () => {
      active = false;
    };
  }, [code, id]);

  if (error) {
    return (
      <div className="mermaid-error">
        Mermaid 渲染失败:
        <pre>{error}</pre>
      </div>
    );
  }

  if (!svg) {
    return <div className="mermaid-loading">Mermaid 渲染中...</div>;
  }

  return <div className="mermaid-block" dangerouslySetInnerHTML={{ __html: svg }} />;
}
