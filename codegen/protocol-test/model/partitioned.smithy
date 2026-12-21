$version: "2.0"

namespace example.partitioned

use smithy.protocols#rpcv2Cbor

/// Links enough structures to split schemas and model stubs into partitions.
@rpcv2Cbor
service PartitionedTypes {
    version: "2026-12-16"
    operations: [
        GetPartitioned
    ]
}

operation GetPartitioned {
    input := {
        item000: PartitionItem000
        item001: PartitionItem001
        item002: PartitionItem002
        item003: PartitionItem003
        item004: PartitionItem004
        item005: PartitionItem005
        item006: PartitionItem006
        item007: PartitionItem007
        item008: PartitionItem008
        item009: PartitionItem009
        item010: PartitionItem010
        item011: PartitionItem011
        item012: PartitionItem012
        item013: PartitionItem013
        item014: PartitionItem014
        item015: PartitionItem015
        item016: PartitionItem016
        item017: PartitionItem017
        item018: PartitionItem018
        item019: PartitionItem019
        item020: PartitionItem020
        item021: PartitionItem021
        item022: PartitionItem022
        item023: PartitionItem023
        item024: PartitionItem024
        item025: PartitionItem025
        item026: PartitionItem026
        item027: PartitionItem027
        item028: PartitionItem028
        item029: PartitionItem029
        item030: PartitionItem030
        item031: PartitionItem031
        item032: PartitionItem032
        item033: PartitionItem033
        item034: PartitionItem034
        item035: PartitionItem035
        item036: PartitionItem036
        item037: PartitionItem037
        item038: PartitionItem038
        item039: PartitionItem039
        item040: PartitionItem040
        item041: PartitionItem041
        item042: PartitionItem042
        item043: PartitionItem043
        item044: PartitionItem044
        item045: PartitionItem045
        item046: PartitionItem046
        item047: PartitionItem047
        item048: PartitionItem048
        item049: PartitionItem049
        item050: PartitionItem050
        item051: PartitionItem051
        item052: PartitionItem052
        item053: PartitionItem053
        item054: PartitionItem054
        item055: PartitionItem055
        item056: PartitionItem056
        item057: PartitionItem057
        item058: PartitionItem058
        item059: PartitionItem059
        item060: PartitionItem060
        item061: PartitionItem061
        item062: PartitionItem062
        item063: PartitionItem063
        item064: PartitionItem064
        item065: PartitionItem065
        item066: PartitionItem066
        item067: PartitionItem067
        item068: PartitionItem068
        item069: PartitionItem069
        item070: PartitionItem070
        item071: PartitionItem071
        item072: PartitionItem072
        item073: PartitionItem073
        item074: PartitionItem074
        item075: PartitionItem075
        item076: PartitionItem076
        item077: PartitionItem077
        item078: PartitionItem078
        item079: PartitionItem079
        item080: PartitionItem080
        item081: PartitionItem081
        item082: PartitionItem082
        item083: PartitionItem083
        item084: PartitionItem084
        item085: PartitionItem085
        item086: PartitionItem086
        item087: PartitionItem087
        item088: PartitionItem088
        item089: PartitionItem089
        item090: PartitionItem090
        item091: PartitionItem091
        item092: PartitionItem092
        item093: PartitionItem093
        item094: PartitionItem094
        item095: PartitionItem095
        item096: PartitionItem096
        item097: PartitionItem097
        item098: PartitionItem098
        item099: PartitionItem099
        item100: PartitionItem100
        item101: PartitionItem101
        item102: PartitionItem102
        item103: PartitionItem103
        item104: PartitionItem104
        item105: PartitionItem105
        item106: PartitionItem106
        item107: PartitionItem107
        item108: PartitionItem108
        item109: PartitionItem109
        item110: PartitionItem110
        item111: PartitionItem111
        item112: PartitionItem112
        item113: PartitionItem113
        item114: PartitionItem114
        item115: PartitionItem115
        item116: PartitionItem116
        item117: PartitionItem117
        item118: PartitionItem118
        item119: PartitionItem119
        item120: PartitionItem120
        item121: PartitionItem121
        item122: PartitionItem122
        item123: PartitionItem123
        item124: PartitionItem124
        item125: PartitionItem125
        item126: PartitionItem126
        item127: PartitionItem127
        item128: PartitionItem128
        item129: PartitionItem129
        item130: PartitionItem130
        item131: PartitionItem131
        item132: PartitionItem132
        item133: PartitionItem133
        item134: PartitionItem134
        item135: PartitionItem135
        item136: PartitionItem136
        item137: PartitionItem137
        item138: PartitionItem138
        item139: PartitionItem139
        item140: PartitionItem140
        item141: PartitionItem141
        item142: PartitionItem142
        item143: PartitionItem143
        item144: PartitionItem144
        item145: PartitionItem145
        item146: PartitionItem146
        item147: PartitionItem147
        item148: PartitionItem148
        item149: PartitionItem149
        item150: PartitionItem150
        item151: PartitionItem151
        item152: PartitionItem152
        item153: PartitionItem153
        item154: PartitionItem154
        item155: PartitionItem155
        item156: PartitionItem156
        item157: PartitionItem157
        item158: PartitionItem158
        item159: PartitionItem159
        item160: PartitionItem160
        item161: PartitionItem161
        item162: PartitionItem162
        item163: PartitionItem163
        item164: PartitionItem164
        item165: PartitionItem165
        item166: PartitionItem166
        item167: PartitionItem167
        item168: PartitionItem168
        item169: PartitionItem169
        item170: PartitionItem170
        item171: PartitionItem171
        item172: PartitionItem172
        item173: PartitionItem173
        item174: PartitionItem174
        item175: PartitionItem175
        item176: PartitionItem176
        item177: PartitionItem177
        item178: PartitionItem178
        item179: PartitionItem179
        item180: PartitionItem180
        item181: PartitionItem181
        item182: PartitionItem182
        item183: PartitionItem183
        item184: PartitionItem184
        item185: PartitionItem185
        item186: PartitionItem186
        item187: PartitionItem187
        item188: PartitionItem188
        item189: PartitionItem189
        item190: PartitionItem190
        item191: PartitionItem191
        item192: PartitionItem192
        item193: PartitionItem193
        item194: PartitionItem194
        item195: PartitionItem195
        item196: PartitionItem196
        item197: PartitionItem197
        item198: PartitionItem198
        item199: PartitionItem199
        item200: PartitionItem200
        item201: PartitionItem201
        item202: PartitionItem202
        item203: PartitionItem203
        item204: PartitionItem204
        item205: PartitionItem205
        item206: PartitionItem206
        item207: PartitionItem207
        item208: PartitionItem208
        item209: PartitionItem209
        item210: PartitionItem210
        item211: PartitionItem211
        item212: PartitionItem212
        item213: PartitionItem213
        item214: PartitionItem214
        item215: PartitionItem215
        item216: PartitionItem216
        item217: PartitionItem217
        item218: PartitionItem218
        item219: PartitionItem219
        item220: PartitionItem220
        item221: PartitionItem221
        item222: PartitionItem222
        item223: PartitionItem223
        item224: PartitionItem224
        item225: PartitionItem225
        item226: PartitionItem226
        item227: PartitionItem227
        item228: PartitionItem228
        item229: PartitionItem229
        item230: PartitionItem230
        item231: PartitionItem231
        item232: PartitionItem232
        item233: PartitionItem233
        item234: PartitionItem234
        item235: PartitionItem235
        item236: PartitionItem236
        item237: PartitionItem237
        item238: PartitionItem238
        item239: PartitionItem239
        item240: PartitionItem240
        item241: PartitionItem241
        item242: PartitionItem242
        item243: PartitionItem243
        item244: PartitionItem244
        item245: PartitionItem245
        item246: PartitionItem246
        item247: PartitionItem247
        item248: PartitionItem248
        item249: PartitionItem249
        item250: PartitionItem250
        item251: PartitionItem251
        item252: PartitionItem252
        item253: PartitionItem253
        item254: PartitionItem254
        item255: PartitionItem255
        item256: PartitionItem256
        item257: PartitionItem257
        item258: PartitionItem258
        item259: PartitionItem259
    }
}

structure PartitionItem000 {
    value: String
}

structure PartitionItem001 {
    value: String
}

structure PartitionItem002 {
    value: String
}

structure PartitionItem003 {
    value: String
}

structure PartitionItem004 {
    value: String
}

structure PartitionItem005 {
    value: String
}

structure PartitionItem006 {
    value: String
}

structure PartitionItem007 {
    value: String
}

structure PartitionItem008 {
    value: String
}

structure PartitionItem009 {
    value: String
}

structure PartitionItem010 {
    value: String
}

structure PartitionItem011 {
    value: String
}

structure PartitionItem012 {
    value: String
}

structure PartitionItem013 {
    value: String
}

structure PartitionItem014 {
    value: String
}

structure PartitionItem015 {
    value: String
}

structure PartitionItem016 {
    value: String
}

structure PartitionItem017 {
    value: String
}

structure PartitionItem018 {
    value: String
}

structure PartitionItem019 {
    value: String
}

structure PartitionItem020 {
    value: String
}

structure PartitionItem021 {
    value: String
}

structure PartitionItem022 {
    value: String
}

structure PartitionItem023 {
    value: String
}

structure PartitionItem024 {
    value: String
}

structure PartitionItem025 {
    value: String
}

structure PartitionItem026 {
    value: String
}

structure PartitionItem027 {
    value: String
}

structure PartitionItem028 {
    value: String
}

structure PartitionItem029 {
    value: String
}

structure PartitionItem030 {
    value: String
}

structure PartitionItem031 {
    value: String
}

structure PartitionItem032 {
    value: String
}

structure PartitionItem033 {
    value: String
}

structure PartitionItem034 {
    value: String
}

structure PartitionItem035 {
    value: String
}

structure PartitionItem036 {
    value: String
}

structure PartitionItem037 {
    value: String
}

structure PartitionItem038 {
    value: String
}

structure PartitionItem039 {
    value: String
}

structure PartitionItem040 {
    value: String
}

structure PartitionItem041 {
    value: String
}

structure PartitionItem042 {
    value: String
}

structure PartitionItem043 {
    value: String
}

structure PartitionItem044 {
    value: String
}

structure PartitionItem045 {
    value: String
}

structure PartitionItem046 {
    value: String
}

structure PartitionItem047 {
    value: String
}

structure PartitionItem048 {
    value: String
}

structure PartitionItem049 {
    value: String
}

structure PartitionItem050 {
    value: String
}

structure PartitionItem051 {
    value: String
}

structure PartitionItem052 {
    value: String
}

structure PartitionItem053 {
    value: String
}

structure PartitionItem054 {
    value: String
}

structure PartitionItem055 {
    value: String
}

structure PartitionItem056 {
    value: String
}

structure PartitionItem057 {
    value: String
}

structure PartitionItem058 {
    value: String
}

structure PartitionItem059 {
    value: String
}

structure PartitionItem060 {
    value: String
}

structure PartitionItem061 {
    value: String
}

structure PartitionItem062 {
    value: String
}

structure PartitionItem063 {
    value: String
}

structure PartitionItem064 {
    value: String
}

structure PartitionItem065 {
    value: String
}

structure PartitionItem066 {
    value: String
}

structure PartitionItem067 {
    value: String
}

structure PartitionItem068 {
    value: String
}

structure PartitionItem069 {
    value: String
}

structure PartitionItem070 {
    value: String
}

structure PartitionItem071 {
    value: String
}

structure PartitionItem072 {
    value: String
}

structure PartitionItem073 {
    value: String
}

structure PartitionItem074 {
    value: String
}

structure PartitionItem075 {
    value: String
}

structure PartitionItem076 {
    value: String
}

structure PartitionItem077 {
    value: String
}

structure PartitionItem078 {
    value: String
}

structure PartitionItem079 {
    value: String
}

structure PartitionItem080 {
    value: String
}

structure PartitionItem081 {
    value: String
}

structure PartitionItem082 {
    value: String
}

structure PartitionItem083 {
    value: String
}

structure PartitionItem084 {
    value: String
}

structure PartitionItem085 {
    value: String
}

structure PartitionItem086 {
    value: String
}

structure PartitionItem087 {
    value: String
}

structure PartitionItem088 {
    value: String
}

structure PartitionItem089 {
    value: String
}

structure PartitionItem090 {
    value: String
}

structure PartitionItem091 {
    value: String
}

structure PartitionItem092 {
    value: String
}

structure PartitionItem093 {
    value: String
}

structure PartitionItem094 {
    value: String
}

structure PartitionItem095 {
    value: String
}

structure PartitionItem096 {
    value: String
}

structure PartitionItem097 {
    value: String
}

structure PartitionItem098 {
    value: String
}

structure PartitionItem099 {
    value: String
}

structure PartitionItem100 {
    value: String
}

structure PartitionItem101 {
    value: String
}

structure PartitionItem102 {
    value: String
}

structure PartitionItem103 {
    value: String
}

structure PartitionItem104 {
    value: String
}

structure PartitionItem105 {
    value: String
}

structure PartitionItem106 {
    value: String
}

structure PartitionItem107 {
    value: String
}

structure PartitionItem108 {
    value: String
}

structure PartitionItem109 {
    value: String
}

structure PartitionItem110 {
    value: String
}

structure PartitionItem111 {
    value: String
}

structure PartitionItem112 {
    value: String
}

structure PartitionItem113 {
    value: String
}

structure PartitionItem114 {
    value: String
}

structure PartitionItem115 {
    value: String
}

structure PartitionItem116 {
    value: String
}

structure PartitionItem117 {
    value: String
}

structure PartitionItem118 {
    value: String
}

structure PartitionItem119 {
    value: String
}

structure PartitionItem120 {
    value: String
}

structure PartitionItem121 {
    value: String
}

structure PartitionItem122 {
    value: String
}

structure PartitionItem123 {
    value: String
}

structure PartitionItem124 {
    value: String
}

structure PartitionItem125 {
    value: String
}

structure PartitionItem126 {
    value: String
}

structure PartitionItem127 {
    value: String
}

structure PartitionItem128 {
    value: String
}

structure PartitionItem129 {
    value: String
}

structure PartitionItem130 {
    value: String
}

structure PartitionItem131 {
    value: String
}

structure PartitionItem132 {
    value: String
}

structure PartitionItem133 {
    value: String
}

structure PartitionItem134 {
    value: String
}

structure PartitionItem135 {
    value: String
}

structure PartitionItem136 {
    value: String
}

structure PartitionItem137 {
    value: String
}

structure PartitionItem138 {
    value: String
}

structure PartitionItem139 {
    value: String
}

structure PartitionItem140 {
    value: String
}

structure PartitionItem141 {
    value: String
}

structure PartitionItem142 {
    value: String
}

structure PartitionItem143 {
    value: String
}

structure PartitionItem144 {
    value: String
}

structure PartitionItem145 {
    value: String
}

structure PartitionItem146 {
    value: String
}

structure PartitionItem147 {
    value: String
}

structure PartitionItem148 {
    value: String
}

structure PartitionItem149 {
    value: String
}

structure PartitionItem150 {
    value: String
}

structure PartitionItem151 {
    value: String
}

structure PartitionItem152 {
    value: String
}

structure PartitionItem153 {
    value: String
}

structure PartitionItem154 {
    value: String
}

structure PartitionItem155 {
    value: String
}

structure PartitionItem156 {
    value: String
}

structure PartitionItem157 {
    value: String
}

structure PartitionItem158 {
    value: String
}

structure PartitionItem159 {
    value: String
}

structure PartitionItem160 {
    value: String
}

structure PartitionItem161 {
    value: String
}

structure PartitionItem162 {
    value: String
}

structure PartitionItem163 {
    value: String
}

structure PartitionItem164 {
    value: String
}

structure PartitionItem165 {
    value: String
}

structure PartitionItem166 {
    value: String
}

structure PartitionItem167 {
    value: String
}

structure PartitionItem168 {
    value: String
}

structure PartitionItem169 {
    value: String
}

structure PartitionItem170 {
    value: String
}

structure PartitionItem171 {
    value: String
}

structure PartitionItem172 {
    value: String
}

structure PartitionItem173 {
    value: String
}

structure PartitionItem174 {
    value: String
}

structure PartitionItem175 {
    value: String
}

structure PartitionItem176 {
    value: String
}

structure PartitionItem177 {
    value: String
}

structure PartitionItem178 {
    value: String
}

structure PartitionItem179 {
    value: String
}

structure PartitionItem180 {
    value: String
}

structure PartitionItem181 {
    value: String
}

structure PartitionItem182 {
    value: String
}

structure PartitionItem183 {
    value: String
}

structure PartitionItem184 {
    value: String
}

structure PartitionItem185 {
    value: String
}

structure PartitionItem186 {
    value: String
}

structure PartitionItem187 {
    value: String
}

structure PartitionItem188 {
    value: String
}

structure PartitionItem189 {
    value: String
}

structure PartitionItem190 {
    value: String
}

structure PartitionItem191 {
    value: String
}

structure PartitionItem192 {
    value: String
}

structure PartitionItem193 {
    value: String
}

structure PartitionItem194 {
    value: String
}

structure PartitionItem195 {
    value: String
}

structure PartitionItem196 {
    value: String
}

structure PartitionItem197 {
    value: String
}

structure PartitionItem198 {
    value: String
}

structure PartitionItem199 {
    value: String
}

structure PartitionItem200 {
    value: String
}

structure PartitionItem201 {
    value: String
}

structure PartitionItem202 {
    value: String
}

structure PartitionItem203 {
    value: String
}

structure PartitionItem204 {
    value: String
}

structure PartitionItem205 {
    value: String
}

structure PartitionItem206 {
    value: String
}

structure PartitionItem207 {
    value: String
}

structure PartitionItem208 {
    value: String
}

structure PartitionItem209 {
    value: String
}

structure PartitionItem210 {
    value: String
}

structure PartitionItem211 {
    value: String
}

structure PartitionItem212 {
    value: String
}

structure PartitionItem213 {
    value: String
}

structure PartitionItem214 {
    value: String
}

structure PartitionItem215 {
    value: String
}

structure PartitionItem216 {
    value: String
}

structure PartitionItem217 {
    value: String
}

structure PartitionItem218 {
    value: String
}

structure PartitionItem219 {
    value: String
}

structure PartitionItem220 {
    value: String
}

structure PartitionItem221 {
    value: String
}

structure PartitionItem222 {
    value: String
}

structure PartitionItem223 {
    value: String
}

structure PartitionItem224 {
    value: String
}

structure PartitionItem225 {
    value: String
}

structure PartitionItem226 {
    value: String
}

structure PartitionItem227 {
    value: String
}

structure PartitionItem228 {
    value: String
}

structure PartitionItem229 {
    value: String
}

structure PartitionItem230 {
    value: String
}

structure PartitionItem231 {
    value: String
}

structure PartitionItem232 {
    value: String
}

structure PartitionItem233 {
    value: String
}

structure PartitionItem234 {
    value: String
}

structure PartitionItem235 {
    value: String
}

structure PartitionItem236 {
    value: String
}

structure PartitionItem237 {
    value: String
}

structure PartitionItem238 {
    value: String
}

structure PartitionItem239 {
    value: String
}

structure PartitionItem240 {
    value: String
}

structure PartitionItem241 {
    value: String
}

structure PartitionItem242 {
    value: String
}

structure PartitionItem243 {
    value: String
}

structure PartitionItem244 {
    value: String
}

structure PartitionItem245 {
    value: String
}

structure PartitionItem246 {
    value: String
}

structure PartitionItem247 {
    value: String
}

structure PartitionItem248 {
    value: String
}

structure PartitionItem249 {
    value: String
}

structure PartitionItem250 {
    value: String
}

structure PartitionItem251 {
    value: String
}

structure PartitionItem252 {
    value: String
}

structure PartitionItem253 {
    value: String
}

structure PartitionItem254 {
    value: String
}

structure PartitionItem255 {
    value: String
}

structure PartitionItem256 {
    value: String
}

structure PartitionItem257 {
    value: String
}

structure PartitionItem258 {
    value: String
    next: PartitionItem259
}

structure PartitionItem259 {
    value: String
    next: PartitionItem258
}
