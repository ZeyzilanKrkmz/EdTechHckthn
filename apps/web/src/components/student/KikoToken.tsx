import kikoImage from "../../assets/mascot/kiko.jpeg";
import "./KikoToken.css";

/** Tiny round Kiko marker ("Kiko is here" on the map). Decorative: the text next to it says it. */
export function KikoToken({ size = 32 }: { size?: number }) {
  return <img className="kiko-token" src={kikoImage} alt="" width={size} height={size} />;
}
