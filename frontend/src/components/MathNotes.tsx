import katex from "katex";

/** Render only delimited math, not arbitrary HTML or Markdown from the model. */
export function MathNotes({text}: {text: string}) {
  const parts = text.split(/(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$)/g);
  return <>{parts.map((part, i) => {
    if (!part) return null;
    if (i%2===0) return <span key={i}>{part}</span>;
    const display = part.startsWith("$$") || part.startsWith("\\[");
    const delimiterLength = part.startsWith("\\") || display ? 2 : 1;
    const expression = part.slice(delimiterLength,-delimiterLength);
    if (expression.length>4000) return <span key={i}>{part}</span>;
    try {
      const markup = katex.renderToString(expression,{displayMode:display,throwOnError:false,trust:false,maxExpand:100,maxSize:20,output:"htmlAndMathml"});
      return display ? <span key={i} className="ss-math-display" dangerouslySetInnerHTML={{__html:markup}}/> : <span key={i} dangerouslySetInnerHTML={{__html:markup}}/>;
    } catch {return <span key={i}>{part}</span>;}
  })}</>;
}
