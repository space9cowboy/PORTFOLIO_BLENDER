/** Lien vers un autre site ; sans texte, il montre son adresse. */
export function LienExterne({ href, texte }: { href: string; texte?: string }) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {texte ?? href.replace(/^https:\/\/(www\.)?|\/$/g, '')}
    </a>
  );
}
