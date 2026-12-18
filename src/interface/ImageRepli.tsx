import imagePiece from '../images/piece-repli.jpg';
import { useEtat } from '../contexte';
import { TEXTES } from '../i18n';

/** Sans WebGL : une image de la pièce, avec le même menu et les mêmes panneaux. */
export function ImageRepli() {
  const langue = useEtat((e) => e.langue);
  const t = TEXTES[langue].sansWebgl;
  return (
    <div className="repli">
      <img src={imagePiece} alt={t.image} />
      <p className="repli-message">{t.message}</p>
    </div>
  );
}
