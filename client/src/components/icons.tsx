import type { ReactNode, SVGProps } from 'react'

export type IconProps = SVGProps<SVGSVGElement> & { size?: number }

/**
 * Marca oficial Focus Solutions (logo F).
 * A parte roxa usa currentColor para acompanhar o tema selecionado;
 * os detalhes internos permanecem brancos.
 */
export const BrandMark = ({ size = 24, ...rest }: IconProps) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 1095 1095"
    fill="none"
    aria-hidden="true"
    {...rest}
  >
    <path
      d="M810 823.12C805.35 820.09 801.5 815.82 797.32 812.16C791.64 807.18 786.04 802.12 780.45 797.03C765.62 783.54 750.3 770.55 735.55 756.96C725.86 748.03 714.01 734.58 700.13 745.6C688.23 755.05 696.41 773.46 698.83 785.54C702.92 805.92 707.36 826.32 711.79 846.64C713.51 854.56 715.25 862.59 716.84 870.55C717.92 875.94 718.69 881.51 720.77 886.67C723.23 892.77 727.35 896.83 731.06 902C726.18 907.83 720.25 913 714.86 918.36C705.51 927.68 696.16 937 686.86 946.35C658.6 974.76 630.31 1003.15 601.88 1031.37C589.67 1043.49 577.48 1055.64 565.37 1067.87C561.1 1072.19 552.57 1082.52 547.5 1084.63C534.79 1074.17 523.26 1060.63 511.54 1048.96C490.48 1028.02 469.53 1006.96 448.54 985.96C387.38 924.78 325.89 863.93 265.02 802.47C237.66 774.85 210.15 747.34 182.51 719.99C173.8 711.37 165.13 702.7 156.5 694C152.74 690.21 147.3 686.25 145.04 681.5C189.53 637.22 234.01 592.94 278.5 548.66C368.17 637.98 457.83 727.31 547.5 816.63C580.33 784.06 613.17 751.49 646 718.92C652.3 726.02 659.92 732.09 669.59 733.77C697.86 738.69 721.56 713.69 714.61 685.78C712.35 676.73 706.65 670.47 700.12 664.26C738.91 625.5 777.71 586.74 816.5 547.98C861.28 592.48 906.06 636.99 950.84 681.5C903.89 728.71 856.95 775.91 810 823.12Z"
      fill="currentColor"
      fillRule="evenodd"
      stroke="currentColor"
      strokeWidth="0.25"
      strokeLinejoin="round"
    />
    <path
      d="M531.5 239C528.96 238.97 526.94 238.22 524.5 238C515.44 237.18 505.28 237.59 496.47 238.97C491.86 239.69 487.14 239.31 482.53 240.03C477.39 240.84 472.37 242.61 467.31 243.81C452.23 247.41 436.68 252.48 423.34 260.84C418.37 263.96 412.81 266.12 408.03 269.53C400.47 274.93 393.51 281.07 386.03 286.53C381.01 290.2 376.07 296.04 372.47 300.97C371.09 302.86 368.91 304.14 367.53 306.03C363.17 312.01 358.61 317.81 354.53 324.03C352.76 326.73 345.99 339.82 344.28 340.78C342.25 341.92 338.94 341.74 336.69 342.19C326.95 344.14 314.8 346.42 310.19 334.31C305.87 322.98 314.75 315.75 322 308.5C336.58 293.92 350.89 279.45 358.5 260C361.42 252.55 363.74 244.29 364.97 236.47C365.76 231.41 365 225.63 365 220.5C365 216.98 365.51 213.01 364.97 209.53C364.11 204.04 362.28 198.75 361.19 193.31C360.28 188.77 359.72 184.23 358.81 179.69C358.13 176.27 356.57 172.92 356.03 169.47C354.65 160.68 358.31 151.43 367.69 149.19C378.61 146.58 385.23 155.73 392 162.5C405.48 175.98 419.52 190.89 437.69 197.81C458.11 205.6 476.91 207.5 498.47 203.97C507.5 202.49 516.49 199.76 525.47 197.97C528.57 197.35 532.26 195.63 535.47 196.03C546.2 197.37 553.86 207.7 549.81 218.31C547.22 225.1 536.83 233.67 531.5 239ZM532.69 257.19C537.97 256.17 544.12 257 549.5 257C556.32 257 562.92 256.93 569.53 257.97C571.8 258.32 574.2 257.68 576.47 258.03C582.56 258.99 588.65 260.61 594.69 261.81C644.68 271.81 689.65 302.01 719.53 342.97C728.79 355.66 738.12 369.76 743.81 384.69C749.01 398.33 754.06 412.41 756.81 426.69C757.69 431.26 758.25 435.97 758.97 440.53C759.32 442.8 758.68 445.2 759.03 447.47C761.08 460.57 761.08 474.45 759.03 487.53C758.68 489.8 759.32 492.2 758.97 494.47C749.14 557.2 716.95 609.97 663.03 644.53C653.77 650.47 643.74 656.84 633.31 660.81C618.27 666.55 603.02 671.79 587.31 674.81C578.46 676.52 569.34 676.58 560.47 677.97C553.2 679.11 544.53 678.14 537.47 677.03C534.22 676.52 530.78 677.48 527.53 676.97C517.65 675.42 508.07 673.52 498.31 671.19C451.12 659.92 408.94 631.05 380.47 592.03C371.21 579.34 361.88 565.24 356.19 550.31C352.59 540.87 349.23 531.47 346.81 521.69C346.12 518.87 344.76 516.16 344.19 513.31C343.01 507.41 341.96 501.39 341.03 495.47C340.73 493.52 341.27 491.48 340.97 489.53C338.66 474.8 338.66 460.2 340.97 445.47C341.32 443.2 340.68 440.8 341.03 438.53C349.45 384.77 377.38 333.01 421.97 300.47C423.11 299.64 423.89 298.36 425.03 297.53C436.5 289.17 452.33 279.28 465.69 274.19C477.42 269.71 489.38 264.65 501.69 262.19C508.93 260.74 516.27 259.17 523.53 258.03C526.61 257.55 529.66 257.77 532.69 257.19ZM546.69 289.19C539.13 290.64 531.16 289.84 523.53 291.03C511.95 292.84 499.76 295.97 488.69 300.19C453.73 313.52 422.98 336.66 402.47 367.97C397.22 375.97 392.01 384.03 388.5 393C385.02 401.88 380.49 410.37 378.19 419.69C373.16 440.07 369.66 462.4 372.97 483.53C373.27 485.48 372.73 487.52 373.03 489.47C384.58 563.21 434.59 622.59 508.31 640.19C523.39 643.79 536.76 645 552.5 645C556.34 645 560.67 645.56 564.47 644.97C579.91 642.55 595.45 640.48 610.31 634.81C642.86 622.4 672.82 601.26 693.47 572.97C696.47 568.86 698.79 564.31 701.53 560.03C705.66 553.58 710.04 546.57 712.81 539.31C715.92 531.16 719.72 522.81 721.81 514.31C724.74 502.47 726.09 490.45 727.97 478.47C728.41 475.62 728 472.38 728 469.5C728 456.21 726.64 446.06 724.19 433.31C723.12 427.75 722.39 422.17 720.81 416.69C718.9 410.07 715.64 403.75 713.19 397.31C696.76 354.22 657.35 318.08 614.69 301.81C596.58 294.91 577.95 290 558.5 290C554.56 290 550.51 288.45 546.69 289.19ZM467.69 359.19C480.34 356.66 491 368.06 488.97 380.47C488.09 385.86 477.94 396.82 474.53 402.03C466.98 413.56 461.16 426.92 459.03 440.53C458.59 443.38 459 446.62 459 449.5C459 453.67 458.39 458.36 459.03 462.47C460.12 469.41 462.23 476.53 464.19 483.31C466.71 492.04 473.55 499.48 474.97 508.53C476.44 517.92 468.93 525.22 460.69 527.19C458.88 527.62 457.52 528.27 455.53 527.97C440.5 525.69 433.98 503.2 429.81 490.69C417.84 454.78 422.71 418.45 442.84 386.34C447.86 378.35 457.92 361.14 467.69 359.19ZM495.69 539.19C498.8 538.56 501.75 539.11 504.69 539.81C523.94 544.41 528.81 569.54 512.03 580.53C509.94 581.9 507.85 583.31 505.31 583.81C493.15 586.24 479.7 578.87 477.19 566.31C474.75 554.13 483.79 541.57 495.69 539.19ZM700.12 664.26C706.65 670.47 712.35 676.73 714.61 685.78C721.56 713.69 697.86 738.69 669.59 733.77C659.92 732.09 652.3 726.02 646 718.92C643.29 713.86 640.29 709.04 639.19 703.31C638.88 701.72 639.22 700.11 638.97 698.53C638.8 697.44 638.1 696.57 638.03 695.47C637.93 693.95 638.73 692.9 638.97 691.47C642.1 672.33 654.24 660.05 673.53 657.03C678.85 656.2 685.27 657.73 690.31 659.19C693.86 660.21 696.76 662.98 700.12 664.26ZM810 823.12C812.12 826.04 815.34 828.12 817.47 831.03C822.8 838.34 827.39 850.4 825.97 859.47C821.9 885.43 804.06 889.99 784.66 902.16C776.52 907.26 764.36 913.51 754.53 911.97C748.63 911.05 741.82 909.15 736.66 905.84C734.69 904.58 733.17 903.11 731.06 902C727.35 896.83 723.23 892.77 720.77 886.67C718.69 881.51 717.92 875.94 716.84 870.55C715.25 862.59 713.51 854.56 711.79 846.64C707.36 826.32 702.92 805.92 698.83 785.54C696.41 773.46 688.23 755.05 700.13 745.6C714.01 734.58 725.86 748.03 735.55 756.96C750.3 770.55 765.62 783.54 780.45 797.03C786.04 802.12 791.64 807.18 797.32 812.16C801.5 815.82 805.35 820.09 810 823.12Z"
      fill="var(--logo-cutout, #ffffff)"
      fillRule="evenodd"
      stroke="var(--logo-cutout, #ffffff)"
      strokeWidth="0.25"
      strokeLinejoin="round"
    />
  </svg>
)

function Solid({ size = 18, children, ...rest }: IconProps & { children: ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
      {...rest}
    >
      {children}
    </svg>
  )
}

/* Ícones geométricos sólidos — um por módulo (concretismo) */

/** Painel / Início: quadrado sólido */
export const GeoHome = (p: IconProps) => (
  <Solid {...p}>
    <rect x="3" y="3" width="14" height="14" />
  </Solid>
)

/** Arquivos / Librarium: duas lombadas verticais */
export const GeoFiles = (p: IconProps) => (
  <Solid {...p}>
    <rect x="3" y="3" width="5" height="14" />
    <rect x="10" y="3" width="7" height="14" />
  </Solid>
)

/** Agenda: círculo sólido */
export const GeoCalendar = (p: IconProps) => (
  <Solid {...p}>
    <circle cx="10" cy="10" r="7" />
  </Solid>
)

/** Mensalidades: meio-círculo sólido */
export const GeoBilling = (p: IconProps) => (
  <Solid {...p}>
    <path d="M3 14A7 7 0 0 1 17 14H3Z" />
    <rect x="3" y="15.5" width="14" height="1.5" />
  </Solid>
)

/** Backlog: três barras horizontais sólidas */
export const GeoBacklog = (p: IconProps) => (
  <Solid {...p}>
    <rect x="3" y="3.5" width="14" height="3" />
    <rect x="3" y="8.5" width="10.5" height="3" />
    <rect x="3" y="13.5" width="7" height="3" />
  </Solid>
)

/** Notebooks: quadrado com canto cortado */
export const GeoNotebooks = (p: IconProps) => (
  <Solid {...p}>
    <path d="M3 3H13L17 7V17H3V3Z" />
  </Solid>
)

/** Assistente IA / Chatbots: losango sólido */
export const GeoChatbots = (p: IconProps) => (
  <Solid {...p}>
    <polygon points="10,2 18,10 10,18 2,10" />
  </Solid>
)

/** Equipe: dois círculos sólidos sobrepostos / em par */
export const GeoTeam = (p: IconProps) => (
  <Solid {...p}>
    <circle cx="7.5" cy="7" r="3.5" />
    <path d="M2 17A5.5 5.5 0 0 1 13 17H2Z" />
    <circle cx="14.5" cy="8.5" r="2.5" />
    <path d="M13.5 17A4 4 0 0 1 18 13.5V17H13.5Z" />
  </Solid>
)

/** Empresas: dois blocos de prédio sólidos */
export const GeoEmpresas = (p: IconProps) => (
  <Solid {...p}>
    <path d="M3 17V4h7v13H3Z" />
    <path d="M10 9h7v8h-7V9Z" />
  </Solid>
)

export const GeoAssinatura = (p: IconProps) => (
  <S {...p}>
    <rect x="2.5" y="5" width="19" height="14" rx="2.5" />
    <path d="M2.5 10h19" />
    <path d="M6 14.5h4" />
  </S>
)

function S({ size = 18, children, ...rest }: IconProps & { children: ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...rest}
    >
      {children}
    </svg>
  )
}

export const IconBook = (p: IconProps) => (
  <S {...p}>
    <path d="M12 6.5C10.7 5.2 8.8 4.5 6.5 4.5c-1.5 0-2.6.3-3.5.7V18c.9-.4 2-.7 3.5-.7 2.3 0 4.2.7 5.5 2 1.3-1.3 3.2-2 5.5-2 1.5 0 2.6.3 3.5.7V5.2c-.9-.4-2-.7-3.5-.7-2.3 0-4.2.7-5.5 2" />
    <path d="M12 6.5V20" />
  </S>
)

export const IconGrid = (p: IconProps) => (
  <S {...p}>
    <rect x="3" y="3" width="7" height="7" rx="1.5" />
    <rect x="14" y="3" width="7" height="7" rx="1.5" />
    <rect x="14" y="14" width="7" height="7" rx="1.5" />
    <rect x="3" y="14" width="7" height="7" rx="1.5" />
  </S>
)

export const IconFolder = (p: IconProps) => (
  <S {...p}>
    <path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z" />
  </S>
)

export const IconCalendar = (p: IconProps) => (
  <S {...p}>
    <rect x="3" y="4" width="18" height="18" rx="2" />
    <path d="M16 2v4M8 2v4M3 10h18" />
  </S>
)

export const IconLayers = (p: IconProps) => (
  <S {...p}>
    <path d="M12 2l9.59 4.36a1 1 0 0 1 0 1.82L12 12.55l-9.59-4.37a1 1 0 0 1 0-1.82L12 2z" />
    <path d="m22 12.17-10 4.55-10-4.55" />
    <path d="m22 17.5-10 4.55-10-4.55" />
  </S>
)

export const IconBot = (p: IconProps) => (
  <S {...p}>
    <path d="M12 8V4" />
    <path d="M9 3.5 12 6l3-2.5" />
    <rect x="4" y="8" width="16" height="12" rx="2.5" />
    <path d="M2 14v2M22 14v2M8 13.5v2M12 13.5v2M16 13.5v2" />
  </S>
)

export const IconNotebook = (p: IconProps) => (
  <S {...p}>
    <path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" />
    <path d="M14 2v4a2 2 0 0 0 2 2h4" />
    <path d="M8 13h8M8 17h8M8 9h2" />
  </S>
)

export const IconSearch = (p: IconProps) => (
  <S {...p}>
    <circle cx="11" cy="11" r="8" />
    <path d="m21 21-4.3-4.3" />
  </S>
)

export const IconUpload = (p: IconProps) => (
  <S {...p}>
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
    <path d="m17 8-5-5-5 5" />
    <path d="M12 3v12" />
  </S>
)

export const IconUsers = (p: IconProps) => (
  <S {...p}>
    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
    <circle cx="9" cy="7" r="4" />
    <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
    <path d="M16 3.13a4 4 0 0 1 0 7.75" />
  </S>
)

export const IconPlus = (p: IconProps) => (
  <S {...p}>
    <path d="M12 5v14M5 12h14" />
  </S>
)

export const IconLogout = (p: IconProps) => (
  <S {...p}>
    <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
    <path d="m16 17 5-5-5-5" />
    <path d="M21 12H9" />
  </S>
)

export const IconSend = (p: IconProps) => (
  <S {...p}>
    <path d="m22 2-7 20-4-9-9-4Z" />
    <path d="M22 2 11 13" />
  </S>
)

export const IconEye = (p: IconProps) => (
  <S {...p}>
    <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z" />
    <circle cx="12" cy="12" r="3" />
  </S>
)

export const IconEyeOff = (p: IconProps) => (
  <S {...p}>
    <path d="m3 3 18 18" />
    <path d="M10.6 5.1A10.9 10.9 0 0 1 12 5c6.5 0 10 7 10 7a17.4 17.4 0 0 1-2.7 3.9" />
    <path d="M6.6 6.6A17.2 17.2 0 0 0 2 12s3.5 7 10 7a10 10 0 0 0 4.2-.9" />
    <path d="M9.9 9.9a3 3 0 0 0 4.2 4.2" />
  </S>
)

export const IconClock = (p: IconProps) => (
  <S {...p}>
    <circle cx="12" cy="12" r="9" />
    <path d="M12 7v5l3 2" />
  </S>
)

export const IconLink = (p: IconProps) => (
  <S {...p}>
    <path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7" />
    <path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7" />
  </S>
)

export const IconTag = (p: IconProps) => (
  <S {...p}>
    <path d="M12.6 2.6a2 2 0 0 0-1.4-.6H4a2 2 0 0 0-2 2v7.2a2 2 0 0 0 .59 1.41l8.6 8.6a2 2 0 0 0 2.82 0l7.19-7.19a2 2 0 0 0 0-2.82Z" />
    <circle cx="7.5" cy="7.5" r="1.5" />
  </S>
)

export const IconChevronRight = (p: IconProps) => (
  <S {...p}>
    <path d="m9 6 6 6-6 6" />
  </S>
)

export const IconMessage = (p: IconProps) => (
  <S {...p}>
    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
  </S>
)

export const IconFile = (p: IconProps) => (
  <S {...p}>
    <path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" />
    <path d="M14 2v4a2 2 0 0 0 2 2h4" />
  </S>
)

export const IconAlert = (p: IconProps) => (
  <S {...p}>
    <path d="m21.7 16.3-7.4-12.8a2.5 2.5 0 0 0-4.4 0L2.5 16.3a2.5 2.5 0 0 0 2.2 3.7h14.8a2.5 2.5 0 0 0 2.2-3.7Z" />
    <path d="M12 9v4" />
    <path d="M12 17h.01" />
  </S>
)

export const IconX = (p: IconProps) => (
  <S {...p}>
    <path d="M18 6 6 18M6 6l12 12" />
  </S>
)

export const IconChart = (p: IconProps) => (
  <S {...p}>
    <path d="M3 3v18h18" />
    <path d="M7 16v-4M12 16V8M17 16v-7" />
  </S>
)

export const IconCheck = (p: IconProps) => (
  <S {...p}>
    <path d="m5 13 4 4L19 7" />
  </S>
)

export const IconExternal = (p: IconProps) => (
  <S {...p}>
    <path d="M15 3h6v6" />
    <path d="M10 14 21 3" />
    <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
  </S>
)

export const IconDownload = (p: IconProps) => (
  <S {...p}>
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
    <path d="m7 10 5 5 5-5" />
    <path d="M12 15V3" />
  </S>
)

export const IconBell = (p: IconProps) => (
  <S {...p}>
    <path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" />
    <path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
  </S>
)

export const IconRefresh = (p: IconProps) => (
  <S {...p}>
    <path d="M21 12a9 9 0 1 1-2.64-6.36" />
    <path d="M21 3v6h-6" />
  </S>
)

export const IconDots = (p: IconProps) => (
  <S {...p} fill="currentColor" stroke="none">
    <circle cx="12" cy="12" r="1.6" />
    <circle cx="19" cy="12" r="1.6" />
    <circle cx="5" cy="12" r="1.6" />
  </S>
)

export const IconTrash = (p: IconProps) => (
  <S {...p}>
    <path d="M3 6h18" />
    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" />
    <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
    <path d="M10 11v6M14 11v6" />
  </S>
)

export const IconEdit = (p: IconProps) => (
  <S {...p}>
    <path d="M12 20h9" />
    <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" />
  </S>
)

export const IconPalette = (p: IconProps) => (
  <S {...p}>
    <path d="M12 2a10 10 0 1 0 0 20c1.4 0 2-.9 2-1.9 0-.6-.3-1.1-.6-1.5-.3-.4-.6-.9-.6-1.5 0-1.2 1-2.1 2.3-2.1h1.9C20.6 15 22 13.5 22 11.6 22 6.3 17.5 2 12 2Z" />
    <circle cx="7.5" cy="10.5" r="1.3" fill="currentColor" stroke="none" />
    <circle cx="12" cy="7.5" r="1.3" fill="currentColor" stroke="none" />
    <circle cx="16.5" cy="10.5" r="1.3" fill="currentColor" stroke="none" />
  </S>
)

export const IconSun = (p: IconProps) => (
  <S {...p}>
    <circle cx="12" cy="12" r="4" />
    <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
  </S>
)

export const IconMoon = (p: IconProps) => (
  <S {...p}>
    <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
  </S>
)

export const GeoAudit = (p: IconProps) => (
  <S {...p}>
    <path d="M12 3 20 7v5c0 5-3.5 7.5-8 9-4.5-1.5-8-4-8-9V7Z" />
    <path d="m9 12 2 2 4-5" />
  </S>
)
