"use strict";
// Seulement dans les pages de l'extension. Rien n'est chargé d'un autre site avant l'accord.
const Activation = (() => {
  const el = (n, t) => { const e=document.createElement(n); if(t)e.textContent=t; return e; };
  async function changer(oui) {
    const resultat = await chrome.runtime.sendMessage({quoi:"activation_changer", oui}).catch(() => null);
    if (resultat?.ok) location.reload();
    return !!resultat?.ok;
  }
  async function verifier() {
    chrome.runtime.onMessage.addListener((m, qui) => { if (qui.id===chrome.runtime.id && m?.quoi==="activation_modifiee") location.reload(); });
    if (await Coffre.active()) return true;
    const box=el("section"), titre=el("h1","Activer l’Atlas des programmes"), info=el("p","Pour retrouver les citations et afficher les contours, l'extension lit l’adresse et le texte des pages des programmes répertoriés. Ce traitement a lieu uniquement dans votre navigateur, sans historique ni profilage.");
    box.style.cssText="max-width:640px;margin:18px auto;padding:18px;line-height:1.55";
    const pdf=el("p","Si vous ouvrez un PDF, son éditeur reçoit la demande après votre autorisation. Les données publiques de l’Atlas sont vérifiées périodiquement, sans cookie ni adresse de programme consulté ; les serveurs reçoivent les informations techniques ordinaires d'une connexion HTTPS.");
    const desist=el("p","Vous pouvez désactiver l'analyse locale à tout moment depuis le menu de l'extension. Sans votre accord, aucune annotation, interception de liens ou vérification réseau n'a lieu.");
    const lien=el("a","Politique de confidentialité"); lien.href=ATLAS+"/extension/confidentialite"; lien.target="_blank"; lien.rel="noopener";
    const b=el("button","J’accepte et j’active l’analyse locale"), erreur=el("p"); b.type="button"; b.style.cssText="display:block;white-space:normal;margin:18px 0;padding:10px 14px;cursor:pointer;font:inherit"; erreur.setAttribute("role","status");
    b.onclick=async()=>{b.disabled=true; if(!(await changer(true))){erreur.textContent="L’accord n’a pas pu être enregistré. L’extension reste inactive.";b.disabled=false;}};
    box.append(titre,info,pdf,desist,lien,b,erreur);document.body.replaceChildren(box); b.focus(); return false;
  }
  function desactiver() {
    const b=el("button","Désactiver l’analyse locale");b.type="button";b.style.marginTop="8px";
    b.onclick=async()=>{b.disabled=true; if(!(await changer(false))){b.disabled=false;b.textContent="Désactivation impossible : réessayer";}};return b;
  }
  return {verifier, desactiver};
})();
